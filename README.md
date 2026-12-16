# LINEBREAK SHIELD

## Where do line-breaking options remain available under defensive engagement?

I wanted to study a practical defensive question: when a defender engages the player on the ball and SkillCorner has tagged a line-breaking passing option, how often is that option recorded as not attempted? I also wanted to see whether the rate differs by defensive phase and by the line the option would threaten.

I chose this question because an engagement around the ball does not tell us by itself whether a passing route has closed. The result can help an analyst decide which situations to review more closely.

### What I found

I analyzed 1,284 unique tagged options from 20 matches. I kept the first recorded defensive engagement for each option, because some options appeared in more than one engagement record. In 723 cases, or 56.3%, the option was marked as not attempted.

After adjusting for match, game state, period, defensive phase, threatened line, the vendor’s danger and xThreat values, simultaneous pressure, repeated engagement, and goal-side status, the not-attempted rate was 25.0 percentage points lower in transition or chaotic phases than in high blocks. It was 13.6 points lower for options associated with the last line than for first-line options. Both differences stayed in the same direction when I left out each match in turn.

The figure shows the raw rates and descriptive intervals. The adjusted comparisons are in the report.

![Recorded non-attempt rates by defensive phase and threatened line](output/linebreak_shield.svg)

### How I did the analysis

I used only the supplied SkillCorner match dynamic-event CSVs. I linked engagements to affected options using the match and option identifiers, then removed repeated records for the same option. Repeated records agreed on whether the option was attempted.

For the adjusted comparison, I used a linear probability model with match fixed effects. I clustered uncertainty by match and used a small-sample correction. The model compares phase groups and threatened lines while accounting for the listed match and event context. I grouped transition, direct, quick-break, set-play, chaotic, and disruption labels because those categories were sparse on their own. The figure’s Wilson intervals are descriptive and do not account for match clustering.

### How to reproduce it

The project uses pandas and NumPy. From the repository root, place the supplied match files under `data/matches/` (one subfolder per match, containing that match’s `*_dynamic_events.csv` file), then run:

```bash
python -m pip install -r requirements.txt
python analyze.py --data-dir data/matches
```

The script writes aggregate results and the figure to the repository’s root `output/` folder. The dataset is not included or redistributed, and the analysis does not require proprietary software.

### What this does and does not show

The attempt field is a SkillCorner annotation. “Not attempted” does not prove that a defender caused the decision, and an attempted pass is not necessarily completed. I therefore treat this as an audit of tagged options under defensive engagement, not a causal measure of defensive success. The local tracking files are Git LFS pointers, so I do not claim to measure player spacing or defensive shape from coordinates. I used no outside data and make no claim that this is the first study of the topic.

I’m sharing the analysis code under the MIT License. The dataset is not included and remains subject to SkillCorner’s terms.
