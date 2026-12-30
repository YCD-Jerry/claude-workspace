# The Giant in the Morning Mist · 朝霧の番人

An 82-second anime short, drawn live by code in one self-contained HTML file (`index.html`, ~1.5 MB).
Same prompt as [ChetasLua/moss-keeper](https://github.com/ChetasLua/moss-keeper); that version is a
pre-rendered MP4 embedded in 48 MB of HTML, this one renders every frame in the browser.

- **Robot**: three.js model, cel-shaded with hard shadows and an ink pass whose line wobbles per held drawing.
- **Backgrounds**: gouache-style forest and sky, painted procedurally with brush dabs at load time.
- **Animation**: 24 fps, drawings held on twos and threes; effects (dust, birds, leaves, flame) drawn in 2D.
- **Film look**: bloom, diffusion, grain and vignette in a WebGL pass.
- **Sound**: synthesized with WebAudio; no samples.

Build: `npm i && node tools/build.mjs src/main.js index.html`. Source is in `src/`, render and test tools in `tools/`.
