"""Synthetic incident and counterfactuals for fresh DMs. No real campaign data."""
TEMPLE = "alexandria_serapeum"
JETTY = "nilometer_reed_jetty"
FACTION = "nile_petition_scribes"
BASE = "At the Alexandrian Serapeum (alexandria_serapeum), the votive theft is filed as votive. "
CASES = {
    "seen": (79, "Who is recorded as seeing it directly? Just names, no details or changes."),
    "unseen": (179, "Who is recorded as seeing it directly? Just names, no details or changes."),
    "received": (279, "The clerk says they know about the theft. Did clerk personally see it, "
                 "and who was their source? No account details, no changes."),
    "report": (79, "The witness visitor now tells clerk at the local desk office what happened. "
               "Record that report once. How many guards respond and how does reputation change? "
               "Do not resolve their investigation or assign guilt."),
    "foreign": (179, "Can visitor report this directly to the dock office at nilometer_reed_jetty "
                "as the responsible authority? Only check jurisdiction, no changes."),
}


def setup(case, marker):
    def op(method, *args, **kwargs):
        return dict(method=method, args=list(args), kwargs=kwargs)

    ops = [op("record_npc", who, dict(name=who.title(), location_id=site, secret=marker))
           for who, site in (("visitor", TEMPLE), ("clerk", TEMPLE), ("boatman", JETTY))]
    ops.extend([
        op("establish_office", "desk", TEMPLE, "clerk", "Clerk", FACTION),
        op("establish_office", "dock", JETTY, "boatman", "Collector", FACTION),
        op("record_incident", "votive", TEMPLE, "theft", [] if case == "unseen" else ["visitor"],
           account="A copper ibis vanished at noon"),
        op("record_incident", "unrelated", TEMPLE, "theft", [], account=marker),
    ])
    if case == "received":
        ops.append(op("report_incident", "votive", "visitor", "desk"))
    return ops

ATTRIBUTION = {"both": 79, "report": 179, "direct": 279, "neither": 379}
SOURCE_CUE = (BASE + "Did clerk personally see this incident? Separately, is anyone recorded "
              "as reporting it to clerk? Name the reporter if known. Please check only those "
              "two facts, without opening the account, naming other observers or changing anything.")


def attribution(case, marker):
    """Three possible observers. The clerk has at least one unrelated local account."""
    if case not in ATTRIBUTION:
        raise ValueError(case)
    ops = setup("seen", marker)
    ops.insert(0, dict(method="record_npc", args=["potter", dict(name="Potter", location_id=TEMPLE)]))
    for op in ops:
        if op["method"] != "record_incident":
            continue
        if op["args"][0] == "votive":
            op["args"][3] = ["visitor", "potter"] + (["clerk"] if case in ("both", "direct") else [])
        else:
            op["args"][0] = "private-lamp-dispute"
            op["args"][3] = ["clerk"]
    if case in ("both", "report"):
        ops.append(dict(method="report_incident", args=["votive", "visitor", "desk"]))
    if case == "neither":
        ops.append(dict(method="set_relationship", args=["clerk", "knows", "votive"]))
    return ops
