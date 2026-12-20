# Playbook: Build a scene

Work on one visual decision per round. The person can point to a difference without knowing its design term. Any renderer that saves an image from a known camera will work.

When this work has an outcome brief, keep its approved requirements, sign-off and both Verify lists. Attach the round notes to that work. Passing the round check never authorizes a build, changes a requirement or replaces the project checks.

## Start once

1. **Use the reference the person chose.** Keep its original file intact. If they supply a crop, align the crop to that original. Exclude other people, eras and studies. Only offer candidate images when no target exists.
2. **Save the starting point.** Record the reference, camera, light, pose, scale and a real render of the starting model. Keep the approved scene and its materials separate from experiments. Check for unsaved edits before opening a copy.
3. **Check what is available.** Reuse approved assets and built-in tools. Respect restrictions on outside images, cost and services.

## Each round

1. **Write the [round brief](../round-brief-shape.md).** Pick one change and say what must stay fixed. Agree on the visual test and stopping limit first. If a view is fixed, write `Extra angles: fixed view only`. Name the files each helper owns. One person or agent combines the changes.
2. **Check the brief.** Run `python3 "$SKILL_DIR"/../shared/check_round_brief.py <brief.md> --root <project>`. Fix a failure before building. A pass only checks the brief.
3. **Study the feature.** Mark the visible contours and overlap on the original. Measure both sides separately. Label soft edges and uncertain ends. A front image gives positions and widths. Treat depth as an estimate and measure the actual model separately.
4. **Build a copy.** For round N, copy the last approved file to a new working file such as `scene-fix2.blend` for the second Blender attempt. Change only the named feature. Check shape in neutral material before judging the final material. Preserve controls and test a return to the starting pose.
5. **Compare real renders.** Keep the camera, resolution and lights fixed. Label the reference, baseline and candidate by version. Show the detail and its larger context. For a fixed view, use only that view. Otherwise use the extra angles to catch flat scenery. Keep technical scores separate from the visual judgment.
6. **Check the check.** Run the unchanged criteria on the starting point, a known bad example and the candidate. For a contour check, try a shifted outline and a missing fold. A correct score must catch both. If the test misses a known case, preserve its results and flag the gap. Agree on a replacement before changing the test.
7. **Validate independently.** Give a fresh reviewer the goal, constraints, reference and matched renders before sharing scores or the builder's choice. Ask where the shape differs and what the tests could miss. Reproduce the findings. Report an unavailable review or disagreement.
8. **Stop at the agreed limit.** Compare and revise within the brief's limit of one to three attempts. Keep each copy. Show remaining differences and any regression at the end of the round. Only the person can approve a candidate. After approval, save the selected working copy as the new version, for example `scene-r2.blend`. Keep earlier versions and the original reference.
