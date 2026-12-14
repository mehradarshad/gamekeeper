function check(value, message) {
  if (!value) throw Error(message + " " + el("status").textContent);
}

function click(root, label) {
  if (root.textContent === label && root.onclick) {
    root.onclick();
    return true;
  }
  return (root.children || []).some(child => click(child, label));
}

async function flush() {
  for (let i = 0; i < 10; i++) await Promise.resolve();
}

async function test() {
  await flush();
  check(requests[0].op === "profile" && el("tabs").hidden, "First launch");
  const form = el("account").children[0].children[1];
  form.children[0].children[0].value = "Ava";
  responses.push({profile:accountFixture});
  form.onsubmit({preventDefault:noop});
  await flush();
  check(requests[1].op === "save_profile" && !el("tabs").hidden, "Sign up");
  responses.push({profile:accountFixture});
  el("profileTab").onclick();
  await flush();
  check(click(el("account"), "ویرایش پروفایل"), "Profile editor");
  el("gamesTab").onclick();
  responses.push({ranking:[{name:"Ava",place:1,me:true,points:3,games:1}],days:7});
  el("rankTab").onclick();
  await flush();
  check(requests.at(-1).days === 7 && el("rankTab")["aria-current"] === "page", "Weekly ranks");
  el("guideTab").onclick();
  check(el("account").children.length >= 14, "Game guide");
  el("gamesTab").onclick();

  const lobby = {phase:"lobby",key:"ABCD23",rev:"a",game:"quiz",host:true,seats:1,
    players:[{name:"Ava",host:true,me:true}],mode:"live",seconds:0};
  const active = {...lobby,phase:"play",rev:"b",text:"Q",rows:[[{label:"A"}]],private:[]};
  const end = {...lobby,phase:"finished",rev:"c",result:"5",winners:["Ava"],replay:0};
  responses.push(lobby,active,end,active);
  changeCount(1);
  openGame(options()[0]);
  el("go").onclick();
  await flush();
  check(requests.at(-1).op === "create" && el("browse").hidden, "Create");
  check(click(el("room"), "شروع بازی"), "Start");
  await flush();
  check(click(el("room"), "A"), "Answer");
  await flush();
  check(requests.at(-1).op === "move" && requests.at(-1).row === 0, "Move");
  check(click(el("room"), "دوباره بازی کنیم · ۰/۱"), "Result");
  await flush();
  check(requests.at(-1).op === "again", "Rematch");
  click(el("room"), "بازی‌ها");

  let cases = 0;
  for (let n = 1; n <= 20; n++) {
    changeCount(n);
    check(el("minus").disabled === (n === 1), "Lower limit");
    check(el("plus").disabled === (n === 20), "Upper limit");
    check(el("roll").hidden === (options().length === 1), "Shuffle availability");
    for (const m of ["live", "online"]) {
      el(m).onclick();
      for (const lang of ["en", "fa"]) {
        el("lang").onclick();
        check(document.documentElement.lang === lang && players() === n, "Language");
        const games = catalog.filter(g => g.low <= n && n <= g.high);
        check(el("list").children.length === games.length, "Filtered games");
        for (const [index, game] of games.entries()) {
          el("list").children[index].onclick();
          check(el("sheet").open && el("hint").textContent, "Details");
          responses.push({...lobby, game:game.k, seats:n, mode:m});
          el("go").onclick();
          await flush();
          const data = requests.at(-1);
          check(data.mode === m && data.players === n && data.game === game.k && data.lang === lang, "Payload");
          check(click(el("room"), lang === "en" ? "Games" : "بازی‌ها"), "Back to games");
          cases++;
        }
      }
    }
  }
  check(!responses.length, "Unused responses");
  print(cases + " choices, profile, ranking, guide, lobby, gameplay and rematch OK");
}

test().catch(error => {
  print("FAIL " + error.stack + " " + error.message);
  quit(1);
});
