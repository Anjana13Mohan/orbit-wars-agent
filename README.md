
# Orbit Wars — Rule-Based Strategy Agent

My submission and engineering log for Kaggle's [Orbit Wars](https://www.kaggle.com/competitions/orbit-wars)
competition — a real-time strategy game where bots command fleets across orbiting
planets to control the board by turn 500.

## What this repo is

Two things, kept honestly separate:

1. *My own agent* — a rule-based bot I built from scratch and iterated ~20 times.
2. *A study of top community agents* — which I ran and analyzed to understand the
   techniques separating mid-field bots from the leaders.

I'm documenting both because the learning is in the gap between them.

## My agent: architecture

Built in pure Python (CPU-only — no ML, no GPU), the bot makes one core decision
repeatedly: *send K ships from planet A to planet B — is it reachable, at what angle,
and how many turns?* Everything else builds on getting that right.

Key components I implemented:

- *Orbit prediction* — planets orbit the central sun at a fixed angular velocity.
  The bot projects each target's future position and aims at where it will be, not
  where it is, using a damped iterative solver that converges on the moving intercept point.
- *Sun-avoidance* — fleets crossing the sun are destroyed. Every launch is checked
  with a point-to-segment distance test against the sun; blocked shots are rejected or re-angled.
- *Production-weighted targeting* — targets scored by distance / (production + 1)
  so the bot prioritizes high-value planets it can actually reach.
- *Exact-capture sizing* — sends defender_ships + 1 for neutrals, and
  defender_ships + production × travel_time + 1 for enemy planets, accounting for
  reinforcement during flight.
- *Fleet tracking* — geometric interception logic to identify which planet each
  in-flight fleet is targeting.

## The iteration story

The bot went through 20+ versions. The honest log of what helped and what didn't
was the most valuable part of the project:

*Helped:* orbit prediction, sun avoidance, production-weighted targeting, proper
fleet-target geometry. My best self-built version stabilized around 865 rating.

*Hurt (and got reverted):* dynamic aggression scaling, defensive reinforcement
logic, global coordination rewrites, and a first-planet-hit check without a proximity
filter. Each seemed smart but lowered the score — the game rewards continuous
tempo and correct aiming over clever strategy layered on shaky mechanics.

The biggest lesson, echoed by strong players in the competition discussion: **fix
aiming first.** No strategy helps if fleets miss their target or fly into the sun.

## Studying the leaders

To understand the gap between ~865 and the 1000+ bots, I ran and analyzed top
public agents. Their advantage wasn't a single trick — it was *forward simulation*
(projecting several turns ahead and scoring outcomes), **early-game capture-sequence
search**, and hundreds of auto-tuned parameters from thousands of self-play games.
I later prototyped a forward-simulation layer on my own bot to internalize the approach.

I also submitted a forked community agent to see a top-tier engine perform on the
live ladder (final rank 543 / ~1080 rating). That result reflects the original
author's engine, not my own code — included here for transparency.

## What I took away

- Real-time strategy AI rewards correct fundamentals over clever heuristics.
- Disciplined, one-change-at-a-time iteration with A/B testing beats big rewrites.
- Reading and understanding stronger solutions is itself a core skill.

## Tech

Python · geometry / trigonometry · Kaggle Environments · rule-based AI

---

*Part of my transition from clinical nutrition into AI/ML — I bring a domain
background in health and a habit of rigorous, evidence-based iteration.*
