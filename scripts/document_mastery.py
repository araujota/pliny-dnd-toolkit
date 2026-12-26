"""Generate player-facing progression tables from actual projected PCs."""

from audit_level_progression import build, DATA
from dm_engine.actor_factory import ActorFactory
from dm_engine.class_systems import options


def main():
    f = ActorFactory(DATA)
    print("""# Plinian class and path index

See [the play guide](CLASS_SYSTEMS.md) for timing, training, rest limits and the meaning of prepared effects. Each entry uses its earliest level. The path tables preserve the traditional labels. The effect column describes the toolkit interpretation. Check the live menu for current dice and remaining uses.

""")
    for cls, subs in f.progression["subclass_definitions"].items():
        print()
        print("##", cls.replace("_", " ").title() + "\n")
        print(
            "Choose one discipline from",
            " or ".join(f.mastery["classes"][cls]["skills"]) + ".\n",
        )
        print("| Level | Class development |\n|---|---|")
        for n in range(1, 21):
            print(
                "|",
                n,
                "|",
                ", ".join(
                    f.progression["class_features"][cls]["level_" + str(n)]["features"]
                ),
                "|",
            )
        for sub in subs:
            d, row, unlock = build(cls, sub)
            print("\n###", sub.replace("_", " ").title() + "\n")
            print("| Level | Feature | Pliny rule |\n|---|---|---|")
            for x in f.mastery["paths"][sub]:
                row.update(character_level=x["level"], character_subclass=sub)
                info = options(d, "hero")
                item = next(
                    v
                    for v in info["milestones"]
                    if v["title"] == x["title"] and v["level"] == x["level"]
                )
                if "technique" in item:
                    k = item["technique"]
                    r = info["techniques"][k]
                    result = (
                        f"`{k}` · "
                        + r["effect"].replace("_", " ")
                        + " "
                        + (r["die"] or "")
                        + " · "
                        + r["target"]
                        + " · "
                        + r["action"]
                    )
                    if r["skills"]:
                        result += " · " + ", ".join(r["skills"])
                elif "action" in item:
                    result = "Combat action `" + item["action"] + "`"
                else:
                    result = item["passive"]
                print("|", x["level"], "|", x["title"], "|", result, "|")


if __name__ == "__main__":
    main()
