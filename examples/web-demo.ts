// Example Playwright recording script for a generic web app demo.
// Adapt the URL, selectors and flow to your actual app. Keep the plain .ts
// name: a .spec.ts or .test.ts file gets picked up by `playwright test`.
//
// Needs Playwright 1.64 or newer for page.screencast and its style option.
// For older versions, see the recordVideo fallback in references/web-capture.md.
//
// Setup:
//   npm install -D playwright tsx
//   npx playwright install chromium
//
// Run (with the app already serving DEMO_URL):
//   npx tsx web-demo.ts
//
// Output: recordings/demo.webm. Convert to GIF per references/web-capture.md.

import { chromium } from 'playwright';

const url = process.env.DEMO_URL ?? 'http://localhost:3000';

async function main() {
  const browser = await chromium.launch();
  try {
    // A 960px-wide page stays readable when the README shows it at 800px.
    const size = { width: 960, height: 600 };
    const page = await browser.newPage({ viewport: size });

    // 1. Load the app and do any login or setup BEFORE recording starts, so the
    //    GIF doesn't open on a blank page or a spinner.
    await page.goto(url);
    await page.getByRole('button', { name: 'Get Started' }).waitFor();

    // 2. Start recording. showActions draws a mouse pointer that moves between
    //    actions; without it, clicks have no visible cause. Hiding the title
    //    matters: it prints raw selectors and any text you type.
    await page.screencast.start({ path: 'recordings/demo.webm', size });
    await page.screencast.showActions({ cursor: 'pointer', style: { title: 'display: none' } });
    await page.waitForTimeout(800); // let the viewer take in the first screen

    // 3. Drive the core flow you want the README to show.
    await page.getByRole('button', { name: 'Get Started' }).click();
    await page.waitForTimeout(500);

    // pressSequentially types visibly; fill() makes the text appear at once.
    await page.getByLabel('Project name').pressSequentially('demo-project', { delay: 60 });
    await page.waitForTimeout(300);

    await page.getByRole('button', { name: 'Create' }).click();
    // Wait for the real result. If the flow breaks, this throws and the script
    // exits non-zero instead of leaving a recording of a broken demo.
    await page.getByText('Project created').waitFor();

    // 4. Hold the result long enough to read, then finalize the video.
    await page.waitForTimeout(2500);
    await page.screencast.stop();
    console.log('Saved recordings/demo.webm');
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
