"""Inspect a sampled decision, including all eight paired continuations."""
import argparse

from study import TASKS, Study, check_hashes


def describe(study, task, start):
    key = task, start
    s = study.starts[key]
    rows = sorted(study.first[key], key=lambda r: r["future"])
    label = ["timeout", "success"]
    print(f"{task.capitalize()} {start}  |  layout {s['layout']}")
    print(f"Original run  |  policy alone {label[s['B']]}  |  with recovery {label[s['F']]}")
    print(f"First correction at step {s['first_step']}. Next query at {s['first_step'] + 5}.")
    print("\nFresh futures     1 2 3 4 5 6 7 8     Goals")
    for cell, name in (("CB", "Take, then stop"), ("CF", "Take, continue"),
                       ("AB", "Skip, then stop"), ("AF", "Skip, continue")):
        vector = [x[cell] for x in rows]
        print(f"{name:<18}{' '.join(map(str, vector))}     {sum(vector)}/8")
    print("1 = goal reached by step 300. Read each column as one paired future.")
    print("\nAfter taking the first correction and leaving help available")
    print("Future   Second correction   Total corrections   End step")
    for r in rows:
        second = r["second_step_CF"] or "none"
        print(f"{r['future']:>6}   {second:>17}   {r['corrections_CF']:>17}   {r['end_CF']:>8}")
    print("\nOne history with eight draws. Each history gets one vote in the task average.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("start", nargs="?", default=105, type=int)
    p.add_argument("--task", choices=TASKS, default="rack")
    p.add_argument("--list", action="store_true", help="list all sampled histories")
    args = p.parse_args()
    check_hashes()
    s = Study.load()
    if args.list:
        for task in TASKS:
            print(task, *sorted(i for t, i in s.first if t == task))
    elif (args.task, args.start) in s.first:
        describe(s, args.task, args.start)
    else:
        p.error(f"{args.task} {args.start} is outside the sample. Use --list for the 64 starts.")


if __name__ == "__main__":
    main()
