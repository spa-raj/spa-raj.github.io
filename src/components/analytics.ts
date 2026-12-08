// Cookie-free visitor counting with GoatCounter (https://www.goatcounter.com).
// Inlined on every page via set:html; scripts/csp.mjs hashes it and allows GOATCOUNTER
// in img-src (the hit pixel) and connect-src (the total counter).
//
// Every page sends one hit to /count (path, title, referrer, screen size). Pages that
// contain an element with [data-visitors] also fetch the site-wide total from
// /counter/TOTAL.json and show it (hidden without JS or if the request fails).
//
// Not counted:
//   - a browser opted out with  https://sparshraj.me/#toggle-goatcounter  (visit again to undo);
//     this sets localStorage "skipgc" = "t", the same flag GoatCounter's own count.js uses,
//   - automated browsers (navigator.webdriver), e.g. headless screenshots and crawlers,
//   - local previews (localhost / 127.0.0.1).
export const GOATCOUNTER = "https://sparshraj.goatcounter.com";

export const analyticsScript = `(()=>{var E="${GOATCOUNTER}",K="skipgc",d=document,l=location,n=navigator,m,x=!1;try{if(l.hash=="#toggle-goatcounter"){if(localStorage.getItem(K)=="t"){localStorage.removeItem(K);m="This browser will be counted again."}else{localStorage.setItem(K,"t");m="Got it: visits from this browser won't be counted."}history.replaceState(null,"",l.pathname+l.search)}x=localStorage.getItem(K)=="t"}catch(e){}if(n.webdriver||/^(localhost|127\\.|\\[::1\\])/.test(l.hostname))x=!0;if(!x){var q=new URLSearchParams({p:l.pathname.replace(/(index)?\\.html$/,"")||"/",t:d.title,r:d.referrer,s:[screen.width,screen.height,devicePixelRatio||1].join(","),rnd:Math.random().toString(36).slice(2)});new Image().src=E+"/count?"+q}d.addEventListener("DOMContentLoaded",()=>{var v=d.querySelector("[data-visitors]");if(v)fetch(E+"/counter/TOTAL.json").then(r=>r.ok?r.json():Promise.reject()).then(j=>{v.querySelector("b").textContent=j.count;v.hidden=!1}).catch(()=>{});if(m){var t=d.createElement("p");t.className="gc-toast";t.setAttribute("role","status");t.textContent=m;d.body.append(t);setTimeout(()=>t.remove(),5e3)}})})()`;
