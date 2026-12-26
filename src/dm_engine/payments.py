"""Exact denominations, optional counterparty-funded change and auditable payments."""
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path

from dm_engine.economy import COIN_ORDER, COIN_RATES


def price(base,region,*,data=None,item_id=None):
    if type(base) is not int or base<0:
        raise ValueError("Price must be a nonnegative integer")
    path=Path(data) if data else Path(__file__).resolve().parents[2]/"data"
    themes=json.loads((path/"world/loot_tables.json").read_text())["regional_loot_themes"]
    theme=themes.get(region,{})
    factor=theme.get("price_modifier",1)
    if item_id and "trade_good_price_modifier" in theme:
        goods=json.loads((path/"rules/pliny_items.json").read_text())["trade_goods"]
        if item_id in goods:
            factor=theme["trade_good_price_modifier"]
    adjusted=int(Decimal(str(factor))*base)
    minimum=base>0 and adjusted==0
    return dict(base_price_cp=base,region_id=region,region_factor=factor,
                rounding="minimum_one_cp" if minimum else "floor",
                adjusted_price_cp=1 if minimum else adjusted)


def value(coins):
    if not isinstance(coins,dict) or any(k not in COIN_RATES or type(v) is not int or v<0 for k,v in coins.items()):
        raise ValueError("Unknown denomination or invalid coin count")
    return sum(COIN_RATES[k]*v for k,v in coins.items())


def exact(coins,amount):
    """Greedy is exact because each denomination divides the next."""
    spent={}
    for unit in reversed(COIN_ORDER):
        n=min(coins.get(unit,0),amount//COIN_RATES[unit])
        if n:
            spent[unit]=n
            amount-=n*COIN_RATES[unit]
    return None if amount else spent


def exchange(payer,receiver,amount,*,allow_change=False):
    if type(amount) is not int or amount<0 or type(allow_change) is not bool:
        raise ValueError("Nonnegative integer price and boolean change policy required")
    if payer is receiver:
        raise ValueError("Distinct purses required")
    balance=value(payer)
    other=value(receiver)
    if balance<amount:
        raise ValueError(f"Insufficient funds: need {amount} cp, have {balance} cp")
    # The minimum overpayment is smaller than the largest tendered coin.
    limit=min(balance-amount,max(COIN_RATES.values())-1) if allow_change else 0
    for over in range(limit+1):
        debits=exact(payer,amount+over)
        change=exact(receiver,over)
        if debits is not None and change is not None:
            for source,dest,coins in ((payer,receiver,debits),(receiver,payer,change)):
                for unit,n in coins.items():
                    source[unit]-=n
                    dest[unit]=dest.get(unit,0)+n
            return dict(amount_cp=amount,debits=debits,change=change,balance_before_cp=balance,
                        balance_cp=value(payer),coins_remaining=deepcopy(payer),
                        receiver_before_cp=other,receiver_after_cp=value(receiver))
    raise ValueError(f"Denomination mismatch: cannot settle {amount} cp with available coins and permitted change")


def purse(d,holder):
    actor=d.actor(holder)
    if actor.hp_current<=0 or actor.is_dead or actor.profile.get("captured_by") or actor.region_id!=d.region:
        raise ValueError("Purse holder is unavailable")
    if actor.character_type=="pc":
        row=d._pc(holder)
        return row.setdefault("wealth",{"gems":[],"trade_goods":[]}).setdefault("coins",{})
    if actor.profile.get("kind")!="named" or actor.profile.get("dungeon_key"):
        raise ValueError("Only an accessible named counterparty can pay or receive")
    return d.actors[holder]["profile"].setdefault("carried_treasure",{}).setdefault("coins",{})


def payment(d,key,payer_id,payee_id,amount_cp,*,reason,purpose,allow_change=False,grant_coins=None):
    if not all(isinstance(s,str) and s.strip() for s in (key,reason)) or type(amount_cp) is not int or amount_cp<=0:
        raise ValueError("Stable payment ID, reason and positive integer amount required")
    if payer_id==payee_id or purpose not in {"grant","expense","transfer","passage","bribe"}:
        raise ValueError("Select a valid purpose and distinct parties")
    req=dict(payer_id=payer_id,payee_id=payee_id,amount_cp=amount_cp,reason=reason,purpose=purpose,
             allow_change=allow_change,grant_coins=grant_coins)
    ledger=d.gs.setdefault("payments",{})
    if key in ledger:
        if ledger[key]["request"]!=req:
            raise ValueError("Payment key already used")
        return {**deepcopy(ledger[key]),"already_applied":True}
    if (payer_id is None)!=(purpose=="grant") or (payee_id is None)!=(purpose=="expense"):
        raise ValueError("Only grants and expenses allow an external source or sink")
    if allow_change and purpose in {"grant","expense"}:
        raise ValueError("Change needs a real counterparty")
    if purpose=="grant":
        if value(grant_coins)!=amount_cp:
            raise ValueError("Declared grant denominations must match the amount")
        payer=deepcopy(grant_coins)
    else:
        if grant_coins is not None:
            raise ValueError("Only grants specify minted denominations")
        payer=purse(d,payer_id)
    receiver={} if payee_id is None else purse(d,payee_id)
    result=exchange(payer,receiver,amount_cp,allow_change=allow_change)
    result.update(payment_key=key,request=deepcopy(req),already_applied=False)
    ledger[key]=deepcopy(result)
    return result


def sell_asset(row,kind,asset_id,quantity,*,broker_percent=0):
    from dm_engine.economy import EconomyMutator, WealthState
    if type(quantity) is not int or quantity<=0 or kind not in ("gems","trade_goods"):
        raise ValueError("Specify gems or trade_goods and a positive quantity")
    wealth=WealthState.from_dict(deepcopy(row["wealth"]))
    identifier="gem_id" if kind=="gems" else "item_id"
    asset=next((a for a in getattr(wealth,kind) if a[identifier]==asset_id),None)
    if not asset or asset["quantity"]<quantity:
        raise ValueError("Insufficient holdings")
    trade=EconomyMutator(wealth)
    before=deepcopy(wealth.coins)
    total=asset["value_cp"]*quantity
    remove=trade.remove_gem if kind=="gems" else trade.remove_trade_good
    if not remove(asset_id,quantity):
        raise ValueError("Unavailable holding")
    earned=trade.sell_item(asset_id,total*(100+broker_percent)//100,haggle=True)
    row["wealth"]=wealth.to_dict()
    return dict(asset_id=asset_id,quantity=quantity,value_cp=total,received_cp=earned,
                coins_received={k:n-before[k] for k,n in wealth.coins.items() if n!=before[k]},
                balance_cp=value(wealth.coins))


def history(campaign, payer_id, payee_id, *, purpose=None, amount_cp=None, after_key=None, cursor=None):
    """Review one directed pair without loading unrelated receipts into DM context."""
    endpoints = (payer_id, payee_id)
    if payer_id == payee_id or any(i is not None and (not isinstance(i, str) or not i.strip())
                                   for i in endpoints):
        raise ValueError("Specify distinct payment endpoints")
    if purpose is not None and purpose not in ("passage", "bribe", "transfer", "grant", "expense"):
        raise ValueError("Unknown payment purpose")
    if amount_cp is not None and (type(amount_cp) is not int or amount_cp <= 0):
        raise ValueError("Use a positive integer amount")
    from dm_engine.campaign_recall import _position, _continuation

    if cursor is not None and after_key is not None:
        raise ValueError("Use cursor alone to continue payment history")
    scope = {"payment-history:" + json.dumps([payer_id, payee_id, purpose, amount_cp])}
    try:
        offset = _position(campaign, scope, cursor)
    except ValueError:
        raise ValueError("Invalid or stale payment cursor. Restart payment history on page one.") from None
    balances = {}
    for row in campaign["characters"]["roster"]:
        pc = row["character_id"]
        if pc in endpoints:
            coins = row.get("wealth", {}).get("coins", {})
            balances[pc] = dict(coins=deepcopy(coins), balance_cp=value(coins))
    if not balances:
        raise ValueError("Specify at least one roster character")
    ledger = campaign["game_state"].get("payments", {})

    def matches(receipt):
        req = receipt["request"]
        return ((req["payer_id"], req["payee_id"]) == endpoints
                and (purpose is None or req["purpose"] == purpose)
                and (amount_cp is None or req["amount_cp"] == amount_cp))

    if after_key is not None and (not isinstance(after_key, str) or after_key not in ledger
                                  or not matches(ledger[after_key])):
        raise ValueError("Restart payment history with the original parties and filters")
    keys = sorted(key for key, entry in ledger.items() if matches(entry))
    if after_key is not None:
        # Compatibility for explicit key lookups on a caller-managed snapshot.
        offset = keys.index(after_key) + 1
    end = offset + 10
    payments = []
    for key in keys[offset:end]:
        entry = ledger[key]
        req = entry["request"]
        payments.append(dict(payment_key=key, reason=req["reason"], purpose=req["purpose"],
                             amount_cp=req["amount_cp"], debits=deepcopy(entry["debits"]),
                             change=deepcopy(entry["change"])))
    result = dict(balances=balances, payments=payments)
    if len(keys) > end:
        result["next_key"] = keys[end - 1]
        result["next_cursor"] = _continuation(campaign, scope, end)
    return result
