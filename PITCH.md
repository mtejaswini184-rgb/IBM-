# Crystal Wrench: a second opinion for the 80% service warning

## The problem

KM-Wächter warns when a car has used 80% or more of its 15,000 km service interval. That is a clear, simple rule, and it does its job: it points to cars that need attention.

What it does not do is rank the cars *below* the line. A car at 79% and a car at 10% both count as "not flagged", although they are not equally likely to need help soon.

## The solution

Crystal Wrench gives every car a risk score from 0 to 100 and sorts the fleet by it. The score uses two things:

- **Service distance** (up to 70 points): how far the car has driven since its last service.
- **Workload** (up to 30 points): how hard the car is used, based on its average daily distance and its load.

It sits next to the 80% rule. The rule itself and its numbers (15,000 km, 80%) are unchanged. A one-page dashboard shows the ranking.

## What we found

I checked it against 120 past cars, 26 of which broke down (22%).

**It does not replace the rule.** The 80% rule flags 32 cars and catches 17 of the 26 breakdowns. Crystal Wrench's top 32 catches the same 17. It is not better at that job, so the rule stays.

**It adds something the rule can't.** The rule leaves 88 cars unflagged, and 9 of them broke down (about 10%). Crystal Wrench ranks those 88 against each other:

- Its 10 highest-risk cars had **3 breakdowns (30%)**, three times the 10% baseline.
- Its 30 lowest-risk cars had **no breakdowns**.

In short: the rule says who needs attention now, and Crystal Wrench suggests who to look at next among the rest.

## Limitations

- **Small data.** Only 120 historical cars and 26 breakdowns. Three breakdowns in a group of 10 is encouraging, but a handful of cars can swing it.
- **Tested on the same data it was built from.** I chose the score's cut-offs after looking at this data. Results on new cars would likely be weaker. This is called in-sample evaluation.
- **Not a prediction.** A high score means "worth a closer look", not "this car will break down". Some high-scoring cars won't, and some low-scoring ones might.
- **Data quality.** Four records are impossible (distance since service is larger than the odometer reading).

## Next step

Test it on new data: score cars now, wait, and compare the ranking to what actually happens. Only then could we say how well it holds up.
