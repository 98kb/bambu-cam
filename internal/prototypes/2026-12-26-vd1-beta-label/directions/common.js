// What the three directions share: the place of the Bambu Cam page in the game, and small edits of its markup.
export const SUB = "<sub>Unofficial. Bambu Cam is not affiliated with or endorsed by Bambu Lab.</sub>";
export const ISSUES = "https://github.com/98kb/bambu-cam/issues";
/** Change the markup of the Bambu Cam page only; other pages stay as they are. */
export const onProgram = (look, edit) => ({ ...look, panel: (h, desk) => { const html = look.panel(h, desk); return h.p.page === "program" && h.p.view !== "update" && h.p.view !== "watcher" ? edit(html, h) : html; } });
/** Put markup after the brand name in the header of the website. */
export const afterBrand = (doc, html) => doc.querySelector(".top .brand")?.insertAdjacentHTML("beforeend", html);
