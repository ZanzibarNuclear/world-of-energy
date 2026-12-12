# Narrative

Design for review. This is how the story is told: a primary arc for each part of the game, scenes on that arc, off-arc text when the player has left it, and time as part of the moment. It does not change scenes, scripts, movement, the hex map, or barriers. `doc/world-map.md` and `doc/barriers.md` stay as they are. The narrator listens to the place the player already occupies and to what he already did.

The mechanism below is what `atomic-adventures` does at commit `18514117e13e93551e060c508b7ce4c474a14ac2` on `main` (August 16, 2026, 6:15 PM Pacific). That repo is reference only. Plot notes in that repo are not the plot of this design.

## The story

The game is the story of Zanzibar discovering and learning to operate a remote power station the world has forgotten. The station is Clearwater Station, beside a river. Generation there is hydro, solar, and nuclear fission, and the station has a sizable battery fleet. He survives by finding enough food and water and getting enough sleep to think clearly.

The narrative has key scenes: the opening that leads to finding Clearwater, the steps to restart the hydropower generator, and eventually taking the e-buggy around the compound and along the road around the mountain.

There is a running narrative with key events the player must work through. That is the story arc. There is a primary story arc for each part of the game. The story is told as the player moves and interacts with the environment. Time is another factor.

That arc is the spine. The player has freedom about behavior, where he goes, and what he tries. He can leave the story arc at any time. Scene descriptions and off-arc narrative should make the game just as interesting off the arc. He rejoins because every key accomplishment is on a story arc.

Anything beyond those sentences is an open question, listed at the end. This document does not fill them in.

## What the reference code does

The running game has the same pieces he described. A story arc is the spine. Scenes are the cards. Text with no beat is the off-arc pool. The clock is a factor in which card can appear. A separate pass decides which card wins. This section is only that code. The proposal is the next section.

### Types

| Name in the contracts | Where it lives | What it is in play |
| --- | --- | --- |
| `StoryArc` | Arc document, normalized by `normalizeStoryArc` | An ordered list of beats, a start beat, and a completion handoff |
| `StoryBeat` | One entry on an arc | The active step of the spine: completion condition, enter and complete effects, authored actions, and the scenes attached to it |
| `Scene` | A prose record. Older storage still calls the row a story beat (`story_beat`, `storyData.beats`) | Trigger, arrival match, time, flag conditions, modes, eyebrow, heading, prose, revisit prose, choices |
| `Choice` | On the scene | A label the player can take. It may move, pass time, set flags, grant milestones, or name the next beat |
| Play mode | `gameState.playMode` | `"story"` or `"open-world"`. Each mode has its own controller |
| Clock | `gameState.clock` | `day`, `minuteOfDay`, `elapsedMinutes` |
| Milestones and flags | `gameState.milestones`, `gameState.flags` | Marks a beat can require, and marks a scene can require |

The seed document in `game/server/story-arc-seed.js` is `story-main`. It contains four arcs: `part-i-opener` (start beat `survive-in-the-woods`), `part-i-fence-hole` (start beat `approach-side-entrance`), `part-i-station` (start beat `look-for-shelter`), and `understand-building`. `part-i-opener` and `part-i-fence-hole` both hand off to `part-i-station` and both land on `look-for-shelter`: the opener because that is `part-i-station`'s start beat, and the fence-hole arc because its `nextBeat` says so. `part-i-station` hands off to `understand-building`. Those ids are the spine the controller knows about. They are not the Clearwater plot.

### Files

| Concern | File |
| --- | --- |
| Story-mode controller, beat advance, choices | `game/src/composables/useStoryArc.js` |
| Scene eligibility, scores, ambient pool | `game/src/composables/storyArcModel.js` |
| Open-world controller | `game/src/composables/useOpenWorldStory.js` |
| Which card `GameView` shows, including revisit prose | `game/src/views/GameView.vue` (`narrativeBeat`) |
| Choice flag filter | `isStoryChoiceAvailable` in `game/src/lib/maps/composables/useFlags.js` |
| Clock and activity drift | `game/src/lib/character/gameTime.js` |
| Save fields for the arc, the beat, and seen scenes | `game/src/composables/useGameState.js` |
| Overlap warning in the builder | `buildStoryBeatMatchWarnings` in `game/src/lib/storyBeatMatchWarnings.js` |
| Scene validation, including `time.phase` | `game/server/story-model.js` |
| Arc validation | `game/server/story-arc-model.js` |
| SQLite scenes and arcs | `game/server/story-repository.js`, `game/server/story-arc-repository.js`, `game/content/atomic-adventures.sqlite` |
| Contracts | `docs/contracts/story-beats.md`, `docs/contracts/play-modes-and-story-mode.md` |

`GameView.vue` builds one card. When `playMode` is `"open-world"`, the card is `useOpenWorldStory`'s scene. Otherwise it is the story-mode `displayScene`. The two controllers do not mix their results.

### The arc

In story mode, `activeArc` is the arc whose id equals `gameState.story.activeArcId`. If no arc has that id, it is the arc with `defaultMode === "story"`. If that is also missing, it is the first arc in the document. In any other play mode, `activeArc` is null.

`activeBeat` is the beat on that arc whose id equals `gameState.story.activeBeatId`. `ensureStarted` writes a story state when the save has none, and it uses the arc's `startBeat`. If the saved beat id is not on the active arc but is on another arc, the active arc id switches to the arc that contains the beat.

The beat changes in `tick` (`useStoryArc.js`), at most ten advances per pass.

1. `recoverBranchToFenceHoleArc` is a special case written in the controller. The branch runs when the flag `compound.fence-hole-passed` is set, `part-i-fence-hole` is not already the active arc and has not been completed, and the player is still on the opener: `activeArcId` is `part-i-opener`, or `activeArcId` is empty while that arc exists, or `activeBeatId` is a beat of `part-i-opener`. The active arc becomes `part-i-fence-hole`. The active beat becomes that arc's `startBeat`, or `approach-side-entrance`, or the first beat.

2. The beat's `onEnter` runs once. The beat id is stored in `enteredBeatIds`. `applyBeatEffect` can advance the clock, set flags, apply effects, grant milestones, open or close or cross a passage, move, or open a stage view.

3. `completesWhen` is tested with `isCompletionConditionMet`. An `anyOf` list is true when any entry is true. Otherwise the condition must name exactly one of `flag`, `facility`, `location`, `holding`, `lesson`, or `milestone`. Zero families or two families are false.
   - `flag`: the flag is set.
   - `facility`: each path on `gameState.facilities` equals the expected value.
   - `location`: the place matches, and the hex, room, or exterior node matches a value or a list.
   - `holding`: the character is carrying the item, or holding it in the named holder.
   - `lesson`: `status` is `"completed"` and `lessons[id].completedAt` is set.
   - `milestone`: `gameState.milestones[id]` is set.

4. When the condition is false, `recoverForwardToLocation` can still move the beat. It runs only when the active beat has no eligible scene. It scans later beats on the same arc and, on the first one whose completion condition is already true, sets `activeBeatId` to that beat. The same `tick` loop then completes that beat if the condition still holds.

5. When the condition is true, `onComplete` runs and the beat id is stored in `completedBeatIds`. The next beat is `beat.next`, found on this arc and then on the other arcs. A beat with no `next` marks the arc complete. `completion.nextArc` switches arcs. The landing beat is `completion.nextBeat`, or that arc's `startBeat`. A completion card stays up until the arc id is in `dismissedCompletionArcIds`.

A choice can also set `nextBeat`, which assigns `activeBeatId` after the choice's time, flags, effects, milestones, and passage edits (`applyChoice`).

Walking away does not, by itself, clear the beat. The beat waits until a completion condition, a `nextBeat` choice, the fence-hole branch, the forward recovery, or an arc handoff says otherwise.

### Scenes on the arc

`normalizeStoryBeat` builds a beat's scene list. If the arc document already has a non-empty `scenes` array, that array is the list. Otherwise the list is the prose record named by the beat's `scene` field, plus every other prose record whose `storyBeat` equals the beat id.

`selectSceneForBeat` searches only that list. `selectBestScene` drops a scene that fails any gate, then keeps the highest score. An equal score keeps the earlier scene in the array.

The gates, in order:

**Trigger** (`triggerMatches`). A scene with `trigger.event` matches only when `context.event` is that same string. `useStoryArc` never sets `context.event`, so an event trigger does not match in the game as `GameView` wires it. `useOpenWorldStory` rejects `trigger.event` outright. Event scenes are a trigger type in the model and are not selected by either controller during play.

If the caller passed an event and the scene has no `trigger.event`, the scene fails. `trigger.place` must equal the player's place when it is set. `trigger.hex` matches only outdoors, on that hex. `trigger.room` matches only indoors, in that room. `trigger.stand` matches only indoors, at that stand. A room trigger with no stand matches every stand in the room. `trigger.exteriorNode` matches only indoors, at that node. A trigger that sets none of these matches every location, and the other gates still apply.

**Mode** (`modeMatches`). An empty `modes` list matches every play mode. Otherwise the list must include `context.playMode`, which defaults to `"story"`.

**Time** (`timeMatches`). Described under Time. A scene that fails the clock is out.

**Flags** (`flagMatches`). `trigger.flag` must be set. `conditions.flag` must be set. Every id in `conditions.flags.all`, or in a plain `conditions.flags` array, must be set. No id in `conditions.flags.not` may be set. Flags may be a `Set`, an array, or a map (`hasValue`). Milestones are not a general scene condition. They enter this pass only through the time fields `afterMilestone` and `beforeMilestone`.

**Arrival** (`matchScore`). The scene may name `match.originHex` (one hex id or a list), `match.mapTransition`, and `match.transitionDirection` (`toLocal` or `toRegional`). If it names any of those and the current action makes none of them relevant, the score is -1 and the scene is out. A scene written for one kind of arrival does not also serve as the default scene for a different refresh.

The action comes from `sceneActionContext`:

| Condition, first match wins | Action |
| --- | --- |
| `context.event` is set | `event` |
| Outdoors, `mapTransition` set, `transitionDirection` is `toRegional` | `exitLocalMap` |
| Outdoors and `originHex` is set | `enterOutdoorHex` |
| Indoors | `enterIndoorLocation` |
| Anything else | `ambientRefresh` |

`originHex` is `outdoor.state.previousId`. `enterOutdoorHex` stays the action while that previous id is set, including while the player stands still. When both a `toRegional` transition and an origin hex are set, `exitLocalMap` wins.

When the field is relevant:

- On `enterOutdoorHex`, the origin list must include `loc.originHex`, and the place must be outdoors. That adds 1.
- On `exitLocalMap` or `enterIndoorLocation`, a `mapTransition` matches when the direction agrees (`toRegional` with an exit, `toLocal` with an enter, or the direction omitted) and `loc.mapTransition` is that id. That adds 1.
- On those same two actions, `transitionDirection` must equal `loc.transitionDirection`. That adds 1.

**Score**, among scenes that passed. Higher wins.

| Piece | Points |
| --- | --- |
| `matchScore` | 0 to 3 from the arrival checks above |
| `timeScore` | +1 for a non-empty `days` list, +1 if `dayFrom` or `dayTo` is set, +1 if either minute bound is set, +1 if either elapsed bound is set, +1 for `afterMilestone`, +1 for `beforeMilestone` |
| `flagScore` | +1 for `trigger.flag`, +1 for `conditions.flag`, +1 per required flag, +1 per forbidden flag |
| `locationSpecificityScore` | hex +1, room +1, stand +2, exterior node +2, event +3 |

`timeScore` and `flagScore` count how many fields are filled. The gates have already required those fields to fit the player. A scene with more filled criteria outranks a plainer scene at the same place. A stand scene (room +1 and stand +2) outranks a room-only scene (room +1) when both are eligible. That preference is explicit in `preferMoreSpecificScene`.

Choices on the winning scene are filtered by `isStoryChoiceAvailable`. A choice with `require` or `conditions` must satisfy those flags. A choice whose only effect is to set flags that are already set is hidden. This changes the buttons. It does not change which scene won.

The first time the player takes a story action or a choice, `markActiveSceneSeen` adds the shown scene id to `seenSceneIds`. `GameView`'s `narrativeBeat` then shows `revisitProse` when that id is already seen and the revisit text is non-empty. Otherwise it shows `prose`. Seen state does not change which scene is selected. The card can appear before it is marked seen, because the mark happens on the action, not on display.

### Off-arc text

`normalizeStoryArcContent` builds `ambientScenes` from the document's `ambientScenes` array and from every prose record in `storyData.beats` whose `storyBeat` is empty (`ambientScenesFromProseBeats`). Those empty links are the unassigned scenes.

`selectAmbientSceneForArc` does not stop at that list. It also takes every scene on every beat of the active arc. Each candidate is tested with `selectBestScene`. The score is `sceneSelectionScore` plus `ambientOrderScore`, which is `(total - index) / (total + 1)`. That fraction is below 1, so it only breaks ties, toward earlier beats and then earlier extra scenes. The winner is marked `ambient: true`. `storyBeatId` is the beat id, or null for an unassigned scene.

`displayScene` is `preferMoreSpecificScene(activeScene, ambientScene)`. The ambient scene is shown when the active beat has no eligible scene. It is also shown when its `sceneSelectionScore` is strictly greater than the active beat's scene. Equal scores keep the active beat's scene. The fraction from `ambientOrderScore` is not part of that comparison.

When the ambient winner has a `storyBeatId`, `displayBeat` becomes that other beat. Authored actions in `storyActions` still come from `activeBeat`. Choices come from the scene on screen. `GameView` uses `displayBeat` as `actionBeat` for the story-forward highlight, so the highlight can follow the other beat while the saved beat stays put.

If neither pool has a scene, `narrativeBeat` is null. The active beat remains.

`buildStoryBeatMatchWarnings` groups scenes that share stand, origin, map transition, direction, time criteria, and flag criteria, and it warns when more than one can overlap. The warning says the first sorted scene wins. It does not split "attached to this beat" from "attached to another beat," and it does not see the cross-beat comparison in `preferMoreSpecificScene`.

The contract in `docs/contracts/story-beats.md` describes ambient prose as a fallback for when the active beat has no matching scene. The function that runs is `preferMoreSpecificScene`, which also takes the higher score. The same contract's "Future Scene Conditions" lists time windows as future work. `timeMatches` already implements those windows. `time.phase` is the exception, below.

### Time

The clock is `createGameClock` in `game/src/lib/character/gameTime.js`. A new clock is day 1, minute of day `12 * 60` (noon), elapsed 0. The formatted calendar starts at `GAME_START_DATE`, July 2, 2126. `advanceGameTime` requires a positive number of minutes and an activity of `resting`, `light`, `moderate`, or `strenuous`. Each minute applies stat drift from the character definition (`driftEffects`) and then moves the clock. The day rolls at `24 * 60` minutes.

Choices, beat effects, and world activity call `advanceGameTime`. A choice uses `timeMinutes`, or `timeUntil` (a day or a `dayOffset`, plus `minuteOfDay`) via `choiceDurationMinutes`. A `timeUntil` that is not still in the future makes the choice fail.

`timeMatches` reads `clock.day`, `floor(clock.minuteOfDay)`, and `clock.elapsedMinutes`.

| Field | Effect when set |
| --- | --- |
| `days` | `clock.day` must be in the list |
| `dayFrom`, `dayTo` | Inclusive bounds on `clock.day` |
| `elapsedFrom`, `elapsedTo` | Inclusive bounds on `clock.elapsedMinutes` |
| `minuteOfDayFrom`, `minuteOfDayTo` | Inclusive bounds on the minute of day. When from is greater than to, the window wraps midnight (`minute >= from` or `minute <= to`) |
| `afterMilestone` | The id is in milestones or in flags |
| `beforeMilestone` | The id is in neither |
| No time fields | The scene passes, even when the clock is missing |
| Any time field, and no clock | The scene fails |

`time.phase` (`morning`, `afternoon`, `evening`, `night`) is normalized and validated in `normalizeBeatTime` and `validateBeatTime` (`game/server/story-model.js`). `hasTimeCriteria`, `timeMatches`, and `timeScore` do not read `phase`. A phase on a saved scene does not change which scene is shown.

`useStoryArc` reevaluates when `day`, `minuteOfDay`, or `elapsedMinutes` changes, and also when play mode, arc id, beat id, the arc document, place, outdoor hex, previous hex, map transition, transition direction, outdoor stand, indoor room, indoor stand, exterior node, flags, milestones, facilities, lessons, or the character revision changes. Facilities, lessons, and the character revision re-run `tick`. They change the card only when the active beat changes. Location, flags, milestones, and the clock are inputs to the scene score itself.

### Open-world mode

`useOpenWorldStory` selects a card only when `playMode` is `"open-world"`. It scans the flat prose map `storyData.beats`. It does not read the arc, the active beat, `time`, `conditions.flags`, or milestones.

A record is eligible when `modes` is empty or includes `"open-world"`, `trigger.event` is absent, and place, hex, room, stand, exterior node, and `trigger.flag` match, with the same stand-versus-room rule as story mode. If `match.originHex`, `mapTransition`, or `transitionDirection` is set, it has to equal the location or the score is -1. There is no action-context test that ignores an arrival field because this refresh is a different kind of action. Story mode has that test. Open-world mode does not.

The score adds the arrival points, plus 1 for a room trigger, 2 for a stand, 1 for a hex, 2 for an exterior node, and 2 when `modes` includes `"open-world"`. The highest score wins. A tie keeps the earlier entry. A scene whose `modes` list includes `open-world` therefore beats a scene with the same trigger and an empty `modes` list. Story mode does not add a bonus when `modes` includes `story`.

The watch list includes the clock, so a clock change refreshes the card. The selector does not use the clock, so a time window cannot change which open-world scene wins. On refresh, the selected id is added to `storySeen` immediately, and revisit text uses that set. Story mode marks a scene seen when the player acts.

The play-modes contract says the title UI starts story mode. Open-world is what a save already set to that mode will load. The contract also says open-world play is a different promise: exploration without being cast as Zanzibar's authored story. That second promise is what the code implements. It is a separate controller, not the "leave the arc and keep reading" path inside story mode.

### Where a card comes from

Persistence is split. Arcs, scenes, and revisions are in `game/content/atomic-adventures.sqlite`. The player save holds play mode, the active arc and beat, completed and entered beats, seen scene ids, milestones, and flags (`useGameState.js`). YAML is an import and export snapshot, not the source the game reads.

Putting the factors in one place:

| Factor | Story mode | Open-world mode |
| --- | --- | --- |
| Active arc and beat | Limits the first pool to that beat's scenes. Other beats' scenes can still win through the ambient pool | Ignored |
| Place: hex, room, stand, exterior node | Trigger gate, then specificity points | Trigger gate, then specificity points |
| How he arrived: origin hex, map transition, direction | Gate when the action makes the field relevant. Irrelevant arrival fields reject the scene | Gate whenever the field is set |
| Named event | Trigger type. The story controller does not pass an event, so these scenes do not match | Rejected |
| `modes` | Must include `story`, or be empty | Must include `open-world`, or be empty. Explicit `open-world` adds 2 |
| Clock: day, day range, minute window, elapsed range | Gate, then points for how many fields are filled | Watched, not applied |
| `time.phase` | Saved and validated. Not applied | Not applied |
| `afterMilestone`, `beforeMilestone` | Gate, then a point each. The id may be a milestone or a flag | Not applied |
| Flags on the trigger and on `conditions` | Gate, then a point per flag | Only `trigger.flag` |
| Unassigned prose (`storyBeat` empty) | Ambient pool | In the flat map, so it competes with everything else |
| Scenes on other beats of this arc | Ambient pool, and a higher score replaces the active beat's scene | Not grouped by beat |
| Seen | Swaps in revisit prose after an action. Does not pick the scene | Swaps in revisit prose as soon as the scene is selected |
| Completion, `nextBeat`, arc handoff, fence-hole flag | Changes the beat, which changes the first pool | Ignored |

## What this design proposes

The player he described is one person. He can leave the spine whenever he wants. The place he walks into should still have something worth reading. He comes back because the accomplishments that matter are on a story arc. The card and the spine should follow that split, so an author can see why a sentence appeared.

The reference's open-world controller is a second promise, with its own selector. Whether that second mode is still wanted is an open question. This design follows the one play he described: the same Zanzibar, on the arc or off it.

### The spine stays on accomplishments

One primary arc is the active arc for the part he is in. The active beat changes when a key accomplishment happens: the beat's completion condition, a choice that names the next beat, or the arc's handoff to the next arc. A branch is another arc selected by an authored condition, the way `part-i-fence-hole` already is, expressed as data on the arc. The controller should not keep a function that names one flag and two arc ids.

Walking to another place does not change the beat. Showing an off-arc card does not change the beat. `recoverForwardToLocation`, which jumps to a later beat when this beat has no scene and that later completion is already true, is a search the author cannot see. A jump belongs in the handoff or in the branch, where it can be read.

This document does not name the parts, and it does not name the beats inside the opening, the hydro restart, or the e-buggy ride. Those steps are open.

### The card is chosen in two steps

Both steps use the story-mode gates that already exist: trigger, mode, time, flags, and arrival match. Specificity is the same point table. A tie keeps the earlier scene, and the builder warns.

1. **On arc.** Scenes attached to the active beat. The highest score is the card. These are the pre-defined scenes for this step of the spine.
2. **Off arc.** Only when step 1 has no scene. Scenes with no beat attachment. The highest score is the card. The beat does not advance. The card does not replace `displayBeat`, and it does not lend another beat's authored actions.

Scenes attached to any other beat are in neither pool. A stand scene on a later beat cannot outrank the active beat's room scene by scoring 3 against 1. That is the change from `selectAmbientSceneForArc`, which puts every beat's scenes in the ambient pool, and from `preferMoreSpecificScene`, which lets that pool win on score.

When both steps are empty, the card stays empty. The beat waits.

Off-arc text is still written by hand. "Ad-hoc" means the moment picked it because he is here, on this clock, and the active beat had nothing to say. It is the same kind of scene, with the same care, because he can leave the arc at any time and the game should still be interesting. It is not a generated line, and it is not a second protagonist.

### Time is part of the moment

A scene may name the fields `timeMatches` already honors: `days`, `dayFrom`, `dayTo`, `minuteOfDayFrom`, `minuteOfDayTo` (including a window that crosses midnight), `elapsedFrom`, `elapsedTo`, `afterMilestone`, and `beforeMilestone`. Those fields sit in the same pass as place. A morning scene and an evening scene at one hex are two moments. The one whose window fits the clock wins on specificity when both would otherwise match. A scene with no time fields remains the default inside its pool.

`time.phase` stays unused. A scene that means evening names a minute window. Adding a second clock word that the selector ignores makes the author think a condition is live.

The clock continues to move with what he does. Durations and the four activity names can stay as `advanceGameTime` defines them until a later design changes them. This document does not set Clearwater's start date or the length of a part.

He survives by finding enough food and water and getting enough sleep to think clearly. The reference clock already drifts character stats while time advances. This design does not define those stats or their thresholds. A scene may be about looking for food, water, or rest. Whether a stat value itself is a scene gate is open.

### Choices

Choices stay on the scene that is showing. Taking one can move, pass time, set a flag, grant a milestone, or name the next beat, as `applyChoice` does now.

A choice that moves him, or lets him eat, drink, or rest, is behavior. It does not have to be a branch of the arc. The arc advances when the choice or the world records a key accomplishment. That is why leaving the arc is free, and why coming back is the accomplishment rather than a puzzle about which mode he is in.

Long-form choices, the choose-your-own-adventure kind, are for a scene whose prose has to fork. They are not how every place gets its paragraph. The place gets its paragraph from the two-step pick. The fork, when there is one, is the list of choices on that scene.

### Authoring

Each scene has one attachment. A beat id means the scene is on arc for that beat. No beat id means the scene is off arc.

The overlap warning should run inside one pool: the scenes of a single beat, or the off-arc scenes. `buildStoryBeatMatchWarnings` is the right kind of check. It should not be asked to referee a contest between pools, because those pools no longer contest. Two scenes that can both match the same place, arrival, time, and flags inside one pool are an authoring warning. The first scene would win, and the author should make the moments distinct before that happens.

An author should be able to point at a place, a beat, and a clock and read two results: the on-arc sentence step 1 would show, and the off-arc sentence step 2 would show if step 1 were empty.

### What this leaves alone

The hex map, the reveal, the camera, and the barrier paths do not change. The narrator receives the place and the interactions those systems already report. It does not choose the next cell, and it does not open a fence or a river.

## Alternatives

He is unsure how long-form narrative with choices should work in Godot, and the narrative might come from a separate system. These four are the ones to weigh. Each one assumes the two-step rule above. They differ in where the sentences are written and what runs the rule.

### A. Scene documents and a Godot narrator

**Authoring.** One readable document per scene, in the repo: id, beat id or none, trigger, arrival match, time, flags, prose, revisit prose, and choices. Any text editor can change them. A later inspector can edit the same fields.

**How a moment is chosen.** A Godot autoload holds the active arc, the active beat, the clock, and the flags. When the place or the clock or the flags change, it runs step 1 on the active beat's documents and step 2 on the unattached documents. The card shows the winner. A choice that names a next beat writes the active beat. A choice that only acts in the world does not.

**Godot.** The autoload, the card, the buttons, the clock, and the save of arc progress.

**Outside Godot.** The scene documents. No second program has to be running.

**Tradeoff.** The rule stays in one small script, next to data a review can diff. A deep choice tree is a long list in a file. Writers do not get a studio built for branching prose. That is acceptable for the first prototype, and it is the reason the other alternatives stay on the list.

### B. Ink or Yarn Spinner

**Authoring.** Knots or nodes in Ink's editor, or nodes in Yarn Spinner. Place ids, beat ids, and clock values are variables the game sets. A choice is a branch in that text.

**How a moment is chosen.** Either the autoload still runs the two-step rule and then enters the knot it chose, or the story text itself tests place, time, and beat and diverts. The first keeps the rule in Godot. The second moves the rule into the prose.

**Godot.** The world, the clock, the save, the card, and the commands a choice returns (move, flag, next beat).

**Outside Godot.** The story project and its compiler.

**Tradeoff.** Long-form forks are what these tools are for, and writers can work without the Godot editor. The on-arc versus off-arc rule is easy to bury inside diverts, which is the problem the current score already has. Place ids in the text have to stay aligned with the game.

### C. Dialogic timelines

**Authoring.** Timelines in the Dialogic addon, inside the Godot editor. Conditions read variables on an autoload: place, beat, clock, flags.

**How a moment is chosen.** Each scene is a timeline whose conditions are the moment. The autoload starts the timeline that fits. On-arc timelines are considered first. Off-arc timelines run when none of those conditions pass.

**Godot.** The timelines, the variables, the card, and the world. The prose lives in the Godot project.

**Outside Godot.** Nothing required.

**Tradeoff.** One tool, and conditions are visible in the editor. Timelines are built for conversations. A hex whose paragraph changes with the clock becomes a pile of conditional timelines, and reviewing the story means opening the editor rather than reading a document.

### D. The atomic-adventures content service

**Authoring.** The Vue story builder and SQLite, as they are: arcs, beats, scenes, choices, and the overlap warning.

**How a moment is chosen.** Godot sends place, interaction, clock, beat, and flags. The service returns the scene. The two-step rule would replace `preferMoreSpecificScene` and the all-beats ambient pool in `storyArcModel.js`. Until that change, the service returns today's higher-score winner, including another beat's scene.

**Godot.** The world, the clock, and the card. Godot asks for the scene and applies the choice the service describes.

**Outside Godot.** The Node content API, the database, and the builder. Live reload of a saved revision can stay.

**Tradeoff.** Authoring already exists, and the builder already warns about overlapping scenes. The port then depends on that service to show a paragraph. The score that lets another beat's scene win stays until someone changes it on that side. The story is not something a person can read inside the Godot project.

### Recommendation

Use **A** for a first prototype. It is the smallest place the two-step rule can be seen, with the sentences in files and the decision in one autoload. B, C, and D stay available once that rule is right. B is the one to revisit if a single scene needs a long fork. D is the one to revisit if the existing builder should remain the place scenes are written. C is the one to revisit if the prose should live entirely in the Godot editor.

The prototype would prove the rule, and only the rule.

It is a small Godot player, separate from `godot/woe-2d`, from `godot/woe-prototype`, and from `bevy/`. It does not use the hex map or the barrier scenes. The places are names in the scene documents. Stand-in sentences are enough. They are not Clearwater's prose.

1. Beat `opening`, place `opening-ground`, no time window. The on-arc card shows.
2. The same place, with a minute window, still on beat `opening`. Inside the window, that card shows. Outside it, the card from 1 shows.
3. The same place, with no beat attachment. This card shows only when beat `opening` has no match. While `opening` matches, this card stays hidden.
4. The same place, attached to beat `later`, with a more specific trigger than the `opening` scene. During beat `opening` it stays hidden.
5. A choice on the first card sets an accomplishment and moves the active beat to `later`. The card from 4 can then show. The card from 3 shows at that place only when beat `later` has no match.

If those five behave that way, the prototype has shown that an on-arc moment wins, that off-arc text fills the gap, that time is part of the moment, that another beat's scene does not steal the card, and that an accomplishment is what puts him back on the spine.

It would not choose the opening's real wording, the hydro steps, the e-buggy ride, the food and sleep meters, or the authoring tool. Those stay open until this rule has been seen.

## Open questions

- What the opening shows before he finds Clearwater.
- What the steps are to restart the hydropower generator.
- What the e-buggy ride shows around the compound and on the road around the mountain.
- How many parts the game has, and the primary arc of each part beyond the scenes named above.
- What solar, nuclear fission, and the battery fleet do in the story.
- What enough food, water, and sleep means, and whether those needs select a scene.
- Whether anyone else is in the story.
- Why the world forgot the station.
- The calendar: which day the story starts, and how long a part lasts.
- Whether the separate open-world mode is still wanted.

## What to settle

The story facts in the first section. The description of the reference selector. The two-step card, with other beats kept out of the pools. Time as a moment, and the open question on food, water, and sleep. Where choices live. The authoring warning inside one pool. Which alternative the prototype uses. What the five checks prove. The open questions.

Nothing in `godot/` or `bevy/` is implemented from this document.
