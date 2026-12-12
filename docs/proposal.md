# How soon can you see around the corner?

**Night Shift · WYŁOM Research · Research proposal · 12 December 2026**

Imagine driving a taxi through North Quay. You pull the joystick left. The taxi turns, but the street ahead still points straight. By the time you see the next curb, you've already made a second steering correction.

Can a stock 64 KB Commodore 64 show you the next stretch of street soon enough to steer by it, with every window in the right place?

## What remains when the model is gone?

WYŁOM is an independent research practice. We want to use the most capable tools we can reach today to expand what people can do tomorrow with the tools they already have. Night Shift is a driving game and a place to test that idea.

A modern computer can spend a day examining half a million views of a street. The C64 might need only five bytes of what it learns. **The discovery can be expensive. The ability must survive without AI.** For this project, a player gets a disk that runs offline on the original machine. Another programmer should be able to rebuild the technique for a street we've never seen, with the models switched off.

That changes how we spend time. If AI saves us a week writing a familiar renderer, we can spend the week finding out whether we needed that renderer at all. Before asking for a thousand faster raycasters, ask what kinds of good answers the word *raycaster* rules out.

Curiosity is enough to start. Follow a hunch for an evening. Change the question halfway through. When we're ready to ask someone to rely on a result, give them the strongest comparison we can make, the costs we moved elsewhere and a way to break our claim.

## What the player gets to keep

The player can take a wrong turn, reverse halfway through it, get out, walk back and find the same neighborhood. A recorded drive is a test. The city must remain open to choices the recording never makes.

Keep the curb readable at the bridge crest. Keep the lights, windows, pedestrians and routes that distinguish one block from another. Preserve collision, traffic, persistent identities and saves. If an optimization helps the driver by making the sidewalk harder to read on foot, the walking test gets a vote.

Our stretch goal is **15 complete street redraws per second, with useful driving cues every 40 ms (25 Hz)**. We will report how often the street changes, how quickly controls produce a visible response and what players can actually do. Each answers a different question.

## Where we are starting

When we build the game, a [street compiler](../src/streetc.py) turns the map into tables and instructions. As you drive, the C64 uses them to work out what you can see and draw it across 40 vertical strips.

[Pulse 25 on main](research.md) lets the car change pose between street redraws. [Tempo](https://github.com/koalabuttz/Night-Shift/tree/61e752e6e9dbfc25b0c6449b9b51a782a2575957) extends that idea to footsteps, the rev bar and patrol lights. Use this pinned Tempo revision as the starting point for all three experiments.

| Same simulated taxi drive | Pulse 25 | Tempo |
| --- | ---: | ---: |
| Full street redraws in 12.56 seconds | 93 | 92 |
| Presentations that reused the street in that interval | 0 | 8 |
| Mean steering sample to angled sprite, four left turns | 42.65 ms | 43.14 ms |
| Packed program | 38,813 bytes | 35,730 bytes |

Tempo produced 204 extra walking sprite changes over the full 424-step tape. It also lost one street redraw in the moving interval. Both facts belong in the result. The [recorded measurements](https://github.com/koalabuttz/Night-Shift/blob/61e752e6e9dbfc25b0c6449b9b51a782a2575957/docs/tempo-results.json) use a CPU simulator at 19,700 cycles per interrupt for this comparison.

At 50 interrupts per second that budget allows about 65,700 cycles per complete view at 15 Hz, including simulation and interrupts. Tempo averaged about 122,500 foreground cycles alone on matched moving views. We need to eliminate substantial work. Even a perfect shortcut for one ray test may leave most of the cost of painting the screen.

## Three experiments to run in parallel

### Parallax · Remember the buildings

On the taxi drive, the 40 strips formed an average of **7.58 uninterrupted runs of wall plane and material**. During turns, 86.9% of columns hit a façade section visible somewhere in the preceding view. Only 8% matched a previous set of vertical drawing parameters. The building persists while its image changes.

Try keeping the visible façades in left-to-right order. Move their projected edges when the camera moves. Where an edge opens a gap, find what has just come into view. Recompute the perspective of windows, roofs, curbs and depth within each run. Fall back to ordinary tracing wherever ownership is uncertain.

The first experiment is smaller. If the outer columns of a four-column group hit the same façade section, can we infer the two inner hits? The naïve rule failed 976 times in an offline sweep. A five-byte table excluded every observed failure while retaining 2,336,900 eligible groups. [The probe notes](visibility-notes.md) give the rule, a counterexample and the limits of that result.

**First decision.** Time the guarded shortcut against Tempo with its existing ray reuse enabled. Charge for finding the far endpoint, checking the table, restoring traversal state and handling misses. Keep the simplest version that reproduces the entire view and saves cycles on unseen routes. If the shortcut costs more than tracing, publish the counterexample and try the ordered list independently.

### Blueprint · Let the street take part in the search

A building set back one map unit might reveal three side streets at once. Moving a corner shop forward might hide all three until the player reaches the crossing. How much of our worst turn did we accidentally design into the street?

Make a small district editor for the offline search. Let it vary setbacks, street widths, intersection shapes, window spacing, architectural details, camera projection and the drawing rules together. Lock the destinations, connections, usable sidewalks, landmark sightlines and activities first. Reject layouts that buy speed by deleting detail, blocking a route or narrowing what the player can see.

Run four comparisons on corresponding journeys. Test the original city and an edited city with both the original renderer and the candidate renderer. Build a slow reference view for each layout. This separates the advantage of an easier street from the advantage of a better algorithm and shows whether the pair works especially well together.

**First decision.** Start at one expensive corner. Ask players to find a landmark, take an unmarked turn and return on foot. Keep a change only if it preserves those abilities and improves the cost of the difficult views. Then freeze the design rules and try them on a second district.

### Afterimage · Give motion its own clocks

When the player presses the brake, the nearest painted dash ought to tell them the car is slowing down. How soon does the distant skyline need to know?

| What changes | First rate to try | What can go wrong |
| --- | --- | --- |
| Steering and immediate feedback | 25 Hz, with a 50 Hz input cue trial | A twitch predicts a turn the player cancels |
| Nearby road markings and reflections | 25 Hz | A stripe slides through the curb |
| Pedestrian position and stride | 12.5 Hz | Feet slide or someone passes through a wall |
| Nearby façades | 10–15 Hz | A doorway separates from its wall |
| Distant buildings | 5–8 Hz | A newly visible street stays hidden |
| Skyline | When the visible heading changes | The horizon drags through a turn |

Start with one lane marking. Between street redraws, use the car's measured displacement to select a new pattern for the existing road characters. Limit writes to cells the last completed view still owns. On a reversal, camera jump or change of visibility, discard the prediction and redraw the affected region. Keep collision and game time authoritative throughout.

**First decision.** Compare the same drive with intermediate changes enabled and held. If the road feels faster but players brake later or misread the curb, revise the cue. Try another layer only after we know what the first one contributed.

## How we search

Give each experiment its own branch. Replay the same controls wherever the layout allows. Ask a model to suggest different ways of representing the work, name the assumption each one drops and predict a case where it will lose. An ordinary program can enumerate a small space exactly. For larger spaces, let the search mutate promising rules, feed it the smallest failing examples and keep alternatives that trade speed for space or clarity differently.

Once each experiment has a result of its own, try them together at the same corner. Can the city designer move a shop so the façade stays visible through the turn? Can the renderer use the time that saves to show a pedestrian stepping off the curb sooner? Test each change separately again on the combined build to find out which ones still earn their keep.

An overnight search might return a table, a code generator, a rule for placing buildings or one view that defeats an entire family of shortcuts. Save enough to reproduce it. Count host time, model use, build complexity and the work a level designer must repeat after moving one wall. A five-byte result that needs a specialist to rebuild it every morning has a real maintenance cost.

Keep the original suggestion if we credit AI with proposing an idea. To claim it accelerated discovery, repeat the search with ordinary tools under a comparable budget. Check earlier work and ask C64 programmers what they call the technique before claiming novelty.

## How we decide what to ship

1. **Catch a convincing mistake.** In [the v5 storefront test](https://github.com/koalabuttz/Night-Shift/blob/2a22b3e409f0d14cd4428fa06e24d6ea543d7dcc/lab/reproduce.py), all 40 wall depths agreed while two windows changed shape. Require an exact renderer to match decoded pixels, color, sprite ownership, visibility and gameplay state. For intentional changes, specify which cells and times may differ and compare everything else.
2. **Leave something unseen.** Use the existing taxi tape, bridge, storefront, countersteering and walking cases for development. Set aside a new district, unfamiliar routes and input sequences before tuning. The existing routes have already influenced our ideas.
3. **Measure the whole drive.** Run both simulated budgets, 19,700 and 17,200 cycles per interrupt. Record median, 95th percentile and worst turn cost, longest gap between fresh views, input delay, missed deadlines, program size and usable RAM after unpacking. Time each change alone and in combination. Two shortcuts can save the same work.
4. **Hand someone the joystick.** Hide build names and vary the order. Ask players to brake at a crossing, reverse on the bridge and steer through a surprise turn. Record missed turns, collisions, corrective steering, visible shimmer and preference separately. Check the finalists in a cycle-accurate emulator and on a stock machine with a real display before making hardware claims.
5. **Try to give the discovery away.** Publish the native program, source, generator, comparison and smallest known failure. Ask another programmer to use the method on an unfamiliar street without our models or help. Record where they get stuck.

A useful breakthrough would let a player take a turn they used to miss, on the same machine, with the same freedom to go anywhere. A failed shortcut can still give the next programmer a four-column test that saves them a week.

A first evening can be as small as [replaying the current drive](research.md) and finding one corner where the player sees the turn too late. Keep that corner. It gives the next idea something concrete to beat.
