const {chromium}=require('playwright');
(async()=>{const [,,svg,out,w,h]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:2});
await p.goto('file://'+svg);await p.waitForTimeout(400);await p.screenshot({path:out});await b.close();})();
