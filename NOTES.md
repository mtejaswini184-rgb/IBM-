# What I checked, and what the agent got wrong

## What the agent got wrong

During the project, I noticed that some of the agent's explanations and results needed further checking. In the analysis script, the docstring contained fixed numbers from the dataset that could become incorrect if the data changed. I asked for these to be removed and for the conclusions to be calculated dynamically.

Another important finding was that Crystal Wrench did not actually outperform the existing 80% maintenance rule. We changed its purpose to prioritising cars that had not yet been flagged by the rule instead of claiming it was a replacement.

## What I checked before I accepted its work

I checked the wear calculation and confirmed that a car with 14,900 km since its last service previously showed 0% wear because of floor division. After the fix, it showed approximately 99.3% wear. I also checked the warning boundary: 12,000 km is flagged, while 11,999 km is not. The maintenance interval remained 15,000 km and the warning threshold remained 80%.

I ran the test suite after the fixes. The final results showed 19 passing tests. I also ran verify.py repeatedly and checked the Git changes to make sure the maintenance settings and verification script were not modified.

For the analysis, I asked the agent to demonstrate that the figures came from the CSV rather than being hardcoded. It tested the script using a modified copy of the CSV, and the results changed when the input data changed.

## What the data actually said

The analysis showed that the distance travelled since the last service was the strongest indicator of breakdown risk. The risk did not rise steadily. Breakdowns stayed low for cars up to about 9,000 km since their last service, rose a little up to 12,000 km, and then jumped sharply near 12,000 km, which is where the 80% maintenance rule draws its line: 16 of the 26 cars in the 12,000 to 15,000 km range (62%) broke down. Average daily kilometres and load factor also showed some relationship with breakdowns, but their signals were weaker.

One surprising finding was that total odometer reading and vehicle age did not show a useful relationship with breakdowns, even though they initially seemed like important factors.

Crystal Wrench and the existing 80% maintenance rule each caught 17 of the 26 breakdowns when compared on the same number of cars (32), so the score does not replace the rule. Its possible value is as an additional watchlist among the 88 cars the rule did not flag. In that group, the 10 cars with the highest risk scores included 3 breakdowns (30%), compared with a baseline of about 10% for all 88 cars, and the 30 lowest-risk cars had no breakdowns. These are small-sample results (3 breakdowns among 10 cars, and 9 breakdowns in the whole group of 88), not guaranteed predictions.

The dataset contained 120 cars and 26 breakdowns. The analysis also identified four questionable records where the distance since the last service was greater than the total odometer reading. The risk score was developed and evaluated on the same 120-car dataset, so its results may be optimistic. Together with the small size of the dataset, this means the results should be treated as patterns, not definite predictions.