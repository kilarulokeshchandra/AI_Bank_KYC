const path = require('path');
const fs = require('fs');
(async () => {
  const puppeteer = require('puppeteer');
  const args = process.argv.slice(2);
  const input = args[0] || path.resolve(__dirname, '..', 'docs', 'END_USER_MANUAL-print.html');
  const output = args[1] || path.resolve(__dirname, '..', 'docs', 'END_USER_MANUAL.pdf');

  if (!fs.existsSync(input)) {
    console.error('Input HTML not found:', input);
    process.exit(2);
  }

  console.log('Launching puppeteer...');
  const browser = await puppeteer.launch({ args: ['--no-sandbox', '--disable-setuid-sandbox'] });
  try {
    const page = await browser.newPage();
    const url = 'file://' + input.replace(/\\/g, '/');
    console.log('Opening', url);
    await page.goto(url, { waitUntil: 'networkidle0' });
    console.log('Rendering PDF to', output);
    await page.pdf({ path: output, format: 'A4', printBackground: true, margin: { top: '20mm', bottom: '20mm', left: '15mm', right: '15mm' } });
    console.log('Saved PDF:', output);
  } catch (err) {
    console.error('Error rendering PDF:', err);
    process.exit(3);
  } finally {
    await browser.close();
  }
})();