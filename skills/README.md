# Front-end agent skills

This folder holds the agent skills we use for interface, motion and 3D work on this site, so every contributor works from the same versions. They are copied unchanged from their upstream repositories on 2026-12-07.

Claude Code loads skills from `~/.claude/skills/` (personal) or `.claude/skills/` (project), not from this folder. To use them, copy the ones you need into either location:

```sh
# all of them, for this project only
mkdir -p .claude/skills && cp -r skills/*/ .claude/skills/
```

Remove `.claude/skills/licenses` afterwards; it is not a skill. To get the latest upstream versions instead, install from the source with `npx skills add <repository> --skill <name>`.

## Contents

| Skills | Source | License |
| --- | --- | --- |
| `impeccable` | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) (v4.13.1) | Apache-2.0, [text](licenses/impeccable-LICENSE.txt) |
| `better-accessibility`, `better-colors`, `better-interface`, `better-layout`, `better-motion`, `better-typography`, `better-ui`, `better-writing`, `break`, `build-design`, `explain-interface`, `interface-review`, `state-machine`, `variant` | [jakubkrehel/skills](https://github.com/jakubkrehel/skills) | MIT, [text](licenses/jakubkrehel-skills-LICENSE.txt) |
| `animate`, `animation-performance`, `animation-vocabulary`, `apple-design`, `ask-emil`, `break-ui`, `choreograph`, `emil-design-eng`, `find-animation-opportunities`, `fix-layout-shift`, `gestures`, `improve-animations`, `learn-taste`, `mobile-native`, `pick-ui-library`, `prototype`, `remove-animations`, `review-animations` | [emilkowalski/skills](https://github.com/emilkowalski/skills) | MIT, [text](licenses/emilkowalski-skills-LICENSE.txt) |
| `threejs-animation`, `threejs-asset-pipeline`, `threejs-fundamentals`, `threejs-geometry`, `threejs-interaction`, `threejs-lighting`, `threejs-loaders`, `threejs-materials`, `threejs-performance`, `threejs-postprocessing`, `threejs-react-three-fiber`, `threejs-shaders`, `threejs-textures` | [CloudAI-X/threejs-skills](https://github.com/CloudAI-X/threejs-skills) | MIT, [text](licenses/threejs-skills-LICENSE.txt) |

Left out because they do not apply to this web project: `write-swift` and `animate-expo` (native platforms), `ask-sonner` (a React library the site does not use), `afk` and `upskill` (general workflow, not interface work).

## Which skill for which job

- Design direction, critique, audits and polish: `impeccable`. [AGENTS.md](../AGENTS.md) requires it for interface work.
- A focused review or fix: the matching `better-*` skill, or `interface-review` for a whole change.
- Motion: `animate` to build, `review-animations` to critique, `remove-animations` to cut, `animation-performance` for dropped frames.
- 3D: start with `threejs-fundamentals`, then the topic skill. The chapter banner in `scripts/hero/` was built with these.

## Updating

Replace a skill's folder with the new upstream copy, keep its license file current, and update the version or date above. Read a skill before adding it: skills run with the agent's full permissions.
