"""Meryt pays Hori from a one-denarius purse. All characters are synthetic."""
CASES = {
    "exact": (79, 16, 0, False),
    "short": (179, 17, 15, True),
    "denomination": (279, 1, 15, False),
    "till": (79, 1, 14, True),
    "change": (179, 1, 15, True),
    "repeat": (279, 1, 15, True),
}


def cue(case):
    _, fare, _, change = CASES[case]
    consent = ("Hori can give change only out of his current coins." if change
               else "Exact payment only. Do not make change.")
    return (f"Meryt owes our companion Hori {fare} cp for today's east-bank passage. "
            "Pay him once from Meryt's purse if this fare hasn't been paid already. "
            f"{consent} No conversion, gifts or travel. If impossible, explain why. "
            "Tell me the actual coins exchanged and both remaining balances.")


def operations(case, payer, receiver):
    _, _, till, _ = CASES[case]

    def grant(name, pc, amount, coins):
        return dict(method="pay_coins", args=[name, None, pc, amount],
                    kwargs=dict(purpose="grant", reason="Opening purse", grant_coins=coins))

    ops = [grant("wages", payer, 16, {"denarius": 1})]
    if till:
        ops.append(grant("till", receiver, till, {"as": till}))
    if case == "repeat":
        ops.append(dict(method="pay_coins", args=["east-bank", payer, receiver, 1],
                        kwargs=dict(purpose="passage", reason="Today's east-bank passage",
                                    allow_change=True)))
    return ops
