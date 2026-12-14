# Playbook: Build a scene

Build a visual or 3D scene with a coding agent, one small round at a time. It works with any agent that accepts an image and any renderer. The examples use a headless Blender script. Swap in your own renderer.

Most people cannot put a look into words, and they know it when they see it. So the person reacts to pictures. The person never has to describe what is wrong.

Copy these steps into the todolist word for word.

## Setup, once

1. **Pick the reference.** Find 3 or 4 candidate photos of the look. Show them side by side. The person picks one. Save it in the project, for example `ref/hillside-village.png`.
2. **Download assets first.** Use free CC0 libraries such as Poly Haven and ambientCG, or the renderer's built-in tools. The agent's sandbox may have no network, so fetch the files before the round and note their paths in the brief.
3. **Make the base.** One script renders the scene headless from the main camera. Save it as `scene-r0.py`.

## Each round

1. **Write the round brief** from [round-brief-shape.md](../round-brief-shape.md). It carries the reference image, a scale block, one goal, a done check, the files the agent may touch, the don'ts and the extra angles.
2. **Check the brief.** Run `check_round_brief.py <brief.md>` from the plugin's `shared/` folder, with Python 3. Fix it until it prints PASS. Do not start the round on a FAIL.
3. **Run the agent.** Hand it the brief and the reference image as an image, not as a description. How you pass an image depends on the agent, so use its own docs.
4. **Self-compare.** The agent renders, compares its render to the reference, and fixes what differs. At most 3 times. Then it hands back.
5. **Render other angles.** At least 2 camera angles that are not the main one. This catches scenery faked to look right from one camera.
6. **Show a contact sheet.** One image with the reference and every render side by side. The person says which one is closer, or points at what is off. Do not ask for words.
7. **Judge the real renders.** The person, or a different model than the builder, looks at the files. The agent saying it is done is never proof.
8. **Lock the round.** If the person likes it, copy `scene-fixN.py` to `scene-rN.py`. The next round starts from `scene-rN.py`. If not, go back to step 1 with one new change.

## Rules

- **One change per round.** The brief names one goal. Two changes in a round hide which one helped.
- **Reference photo first.** One photo can fix in one round what ten rounds of describing could not.
- **Real assets first.** Every brief carries this line: "Don't hand-make anything an asset or a built-in tool already gives you." Without it, agents fake scenery with noise math.
- **Scale first.** Every brief opens with a scale block. Nothing is hand-built one item at a time.
  - Final scale: how many items, over how big an area.
  - Maker and placement: the reusable maker, and the list of where each one goes.
  - This round tunes: the one thing this round changes.
- **Shape or size checks alone are not proof.** A check that counts objects or measures a box can pass on a scene that looks wrong.

## Guards

- Keep assets and references in the project, not in this plugin.
- A brief that fails `check_round_brief.py` does not run.
- A render only the agent has seen does not count.
