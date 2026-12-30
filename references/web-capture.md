# Web App Capture: Playwright + ffmpeg

Recipes for recording a browser demo and turning it into a README-ready GIF. Two stages: record video with Playwright, then convert to GIF with ffmpeg. The ffmpeg filter options below (`palettegen`/`paletteuse`) were verified directly against a local `ffmpeg 8.1.1` install via `ffmpeg -h filter=palettegen` and `ffmpeg -h filter=paletteuse` — run those two commands yourself if your ffmpeg version's option names differ.

## 1. Record with Playwright

Use `page.screencast` (Playwright 1.59+; the options below need 1.64+). You choose when recording starts and where the file goes. Checked by running `examples/web-demo.ts` with Playwright 1.66.1.

### Setup

```bash
npm install -D playwright tsx
npx playwright install chromium
```

`playwright install` also fetches the small ffmpeg build Playwright records with. The ffmpeg on your PATH is separate and is used for the GIF conversion in section 2.

### Recording script

Start from [`examples/web-demo.ts`](../examples/web-demo.ts). The core of it:

```ts
const size = { width: 960, height: 600 };
const page = await browser.newPage({ viewport: size });

await page.goto('http://localhost:3000');
await page.getByRole('button', { name: 'Get Started' }).waitFor(); // app is ready

await page.screencast.start({ path: 'recordings/demo.webm', size });
await page.screencast.showActions({ cursor: 'pointer', style: { title: 'display: none' } });
await page.waitForTimeout(800); // time to take in the first screen

await page.getByRole('button', { name: 'Get Started' }).click();
await page.getByLabel('Project name').pressSequentially('demo-project', { delay: 60 });
await page.getByRole('button', { name: 'Create' }).click();
await page.getByText('Project created').waitFor(); // throws if the flow broke

await page.waitForTimeout(2500); // time to read the result
await page.screencast.stop();
```

Run it with `npx tsx web-demo.ts` while the app is serving.

### Notes

- **Get the app ready first.** Log in, seed data, dismiss cookie banners and wait for content before `screencast.start`. It's the same idea as `Hide`/`Show` in a vhs tape.
- **Keep `showActions` on, with the title hidden.** It draws the mouse pointer that recordings otherwise lack. By default it also captions each action with the raw selector and the typed text, including passwords.
- **Keep the page small.** A 1280px page shrunk to an 800px GIF makes 14px text look like 9px. 960px wide or less stays readable; go narrower if the app's layout allows it.
- **Wait for results, pause for readers.** Use `waitFor()` on something the app shows when a step succeeds, and `waitForTimeout` only for viewing time.
- **Don't name the script `*.spec.ts` or `*.test.ts`.** `playwright test` would pick it up as a test file.
- Keep the whole flow under about 20 seconds.

### Older Playwright: `recordVideo`

Before 1.59, record through the browser context. The video starts when the page opens, so a slow first load is recorded as a blank white page. Measure that and cut it off during conversion:

```ts
const size = { width: 960, height: 600 };
const context = await browser.newContext({
  viewport: size,
  recordVideo: { dir: 'recordings', size }, // same size as the viewport, or it gets scaled
});
const page = await context.newPage();
const opened = Date.now();
await page.goto('http://localhost:3000');
await page.getByRole('button', { name: 'Get Started' }).waitFor();
console.log(`trim: ${((Date.now() - opened) / 1000).toFixed(1)}s`);

// ...drive the demo...

const video = page.video();
await context.close(); // required: the video is only written on close
await video?.saveAs('recordings/demo.webm');
```

Then cut the opening before converting, using the printed number: `ffmpeg -ss 1.6 -i recordings/demo.webm recordings/trimmed.webm`. Check the first frame, since the timing is approximate. There's no pointer this way, so prefer upgrading.

## 2. Convert to GIF: ffmpeg two-pass palette

A naive single-pass conversion (`ffmpeg -i input.webm output.gif`) uses a generic fixed palette and bands badly on anything with gradients, shadows, or antialiased UI. The two-pass `palettegen`/`paletteuse` flow builds a palette from the actual footage first.

### Pass 1: generate the palette

```bash
ffmpeg -i recordings/demo.webm \
  -vf "fps=12,scale=800:-1:flags=lanczos,palettegen=max_colors=128:stats_mode=diff" \
  palette.png
```

- `fps=12` — downsamples to 12 frames/sec. 10-15fps is the target range for a UI demo; anything higher mostly just inflates file size for motion nobody needs to see at that resolution.
- `scale=800:-1:flags=lanczos` — resizes to 800px wide (matches the ~800px README embed guidance), `-1` preserves aspect ratio, `lanczos` is a high-quality resize filter.
- `palettegen=max_colors=128` — caps the generated palette at 128 colors (out of a max of 256); UI screenshots rarely need the full 256 to look clean, and a smaller palette shrinks the final file. Raise to 256 if the demo has photos or rich gradients and looks posterized at 128.
- `stats_mode=diff` — builds the palette from the parts of the frame that change between frames rather than full-frame histograms each time; generally better for mostly-static UI with small moving regions (cursor, typed text, a loading spinner) than the default `full` mode.

### Pass 2: apply the palette

```bash
ffmpeg -i recordings/demo.webm -i palette.png \
  -lavfi "fps=12,scale=800:-1:flags=lanczos [x]; [x][1:v] paletteuse=dither=sierra2_4a" \
  demo.gif
```

- The `fps`/`scale` filters must match pass 1 exactly, or the palette won't line up with the frames it's applied to.
- `paletteuse=dither=sierra2_4a` — error-diffusion dithering that smooths color transitions without the visible cross-hatch pattern of `bayer` dithering. Confirmed options on this filter (from `ffmpeg -h filter=paletteuse`): `bayer`, `heckbert`, `floyd_steinberg`, `sierra2`, `sierra2_4a` (default), `sierra3`, `burkes`, `atkinson`. `sierra2_4a` is a reasonable default; try `bayer` with `bayer_scale` set (0-5) if you want a smaller, more deterministic-looking result instead.

### One-liner alternative (single ffmpeg invocation, filter_complex)

If you'd rather not write an intermediate `palette.png` file:

```bash
ffmpeg -i recordings/demo.webm -filter_complex \
  "[0:v] fps=12,scale=800:-1:flags=lanczos,split [a][b]; [a] palettegen=max_colors=128 [p]; [b][p] paletteuse=dither=sierra2_4a" \
  demo.gif
```

Same result, one command, no intermediate file left on disk.

## 3. Alternative: gifski

If [gifski](https://gif.ski/) is installed, it produces very clean output from a PNG frame sequence (it does its own high-quality quantization, arguably better than ffmpeg's palette filters for photo-real content):

```bash
# extract frames first (ffmpeg does not create the output directory)
mkdir -p frames
ffmpeg -i recordings/demo.webm -vf "fps=12,scale=800:-1" frames/frame-%04d.png

# then encode
gifski -o demo.gif --fps 12 --width 800 frames/frame-*.png
```

Extra step (frame extraction) versus the ffmpeg-only path, so default to the ffmpeg two-pass flow unless gifski is already part of the project's toolchain or the ffmpeg output still looks banded after tuning `max_colors`/`dither`.

## 4. Optimize further with gifsicle

Whichever path produced `demo.gif`, run it through gifsicle before committing — see the main `SKILL.md` Step 4 for the exact flags (`-O3 --lossy=30 --colors 128`). The ffmpeg/gifski steps above already do most of the size reduction; gifsicle's lossy compression and frame-diffing (`-O3`) typically squeezes another 20-40% out on top.
