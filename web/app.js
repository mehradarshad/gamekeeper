const tg = window.Telegram?.WebApp;
const backButton = tg?.isVersionAtLeast?.("6.1") ? tg.BackButton : null;
const el = id => document.getElementById(id);
let en = new URLSearchParams(location.search).get("lang") === "en";
let mode = "live";
let selected = null;
const tr = (fa, eng) => en ? eng : fa;
const players = () => Number(el("size").value);
const options = () => catalog.filter(game => game.low <= players() && players() <= game.high);
const digits = n => en ? String(n) : String(n).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
const playerCount = n => digits(n) + tr(" نفر", n === 1 ? " player" : " players");
const nameOf = game => game[tr("fa", "en")][0].replace(/^\S+\s+/, "");
const colors = {
  spy: "#ffce55", mafia: "#b5acfc", raaz: "#87dfca", fake: "#c5b4ff",
  charades: "#ff9d87", truths: "#ffb8d5", names: "#9bd5ff", dare: "#ffad66",
  who: "#bade89", taboo: "#ff998c", rps: "#9cdded", xo: "#a4e7bb",
  number: "#b1c9ff", quiz: "#ffda65"
};

// Illustrations share a 200 x 130 drawing surface, independent of screen density.
function paint(canvas, key) {
  const ctx = canvas.getContext("2d");
  const ink = "#232035", paper = "#fff9ec", red = "#ff5935", gold = "#ffc338";
  ctx.setTransform(3, 0, 0, 3, 0, 0);
  ctx.clearRect(0, 0, 200, 130);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";

  function shape(path, fill, width = 3, stroke = ink) {
    if (typeof path === "string") path = new Path2D(path);
    if (fill) {
      ctx.fillStyle = fill;
      ctx.fill(path);
    }
    if (width) {
      ctx.lineWidth = width;
      ctx.strokeStyle = stroke;
      ctx.stroke(path);
    }
  }
  function oval(x, y, rx, ry, fill, width = 0) {
    const path = new Path2D();
    path.ellipse(x, y, rx, ry, 0, 0, 2 * Math.PI);
    shape(path, fill, width);
  }
  function tilt(x, y, degrees, draw) {
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(degrees * Math.PI / 180);
    draw();
    ctx.restore();
  }
  function sparkle(x, y, size, color) {
    tilt(x, y, 10, () => {
      ctx.scale(size, size);
      shape("M0 -12 Q1 -1 9 0 Q1 1 0 12 Q-1 1 -9 0 Q-1 -1 0 -12", color, 0);
    });
  }
  function card(x, y, angle, fill, draw) {
    tilt(x, y, angle, () => {
      shape("M-22 -36H22Q28 -36 28 -30V30Q28 36 22 36H-22Q-28 36 -28 30V-30Q-28 -36 -22 -36Z", fill);
      draw();
    });
  }
  function face(happy) {
    oval(-10, -5, 3.5, 7, ink);
    oval(10, -5, 3.5, 7, ink);
    shape(happy ? "M-14 8Q0 27 14 8Z" : "M-12 17Q0 3 12 17", ink, 3);
  }

  oval(100, 116, 52, 5, "#31214322");
  sparkle(35, 44, 1, ink);
  sparkle(161, 30, 1.15, paper);
  sparkle(169, 84, .75, ink);
  sparkle(48, 94, .72, paper);
  oval(51, 25, 2.8, 2.8, paper);
  oval(154, 102, 3, 3, ink);

  switch (key) {
    case "spy":
      tilt(100, 66, -6, () => {
        shape("M-50 47L-34 25-49 10-19 6H21L49 10 34 25 50 47Q0 58 -50 47Z", ink);
        shape("M-29 -6Q-30 30 0 37Q30 30 29 -6Z", "#ffae6f");
        shape("M-39 6L-1 37-20 23M39 6L1 37 20 23", null, 2.5, paper);
        shape("M-32 -2L-25 -37Q-23 -45 -14 -42L-1 -38 15 -44Q24 -46 26 -37L34 -2Z", ink);
        shape("M-29 -19Q0 -13 30 -21L34 -9H-32Z", red, 0);
        shape("M-54 -3Q-3 -18 54 -6Q59 -2 48 1Q0 12 -51 3Q-58 2 -54 -3Z", ink);
        shape("M-30 4H30Q30 24 15 23Q3 23 2 10H-2Q-4 23 -16 23Q-30 23 -30 4", ink, 1);
        shape("M-21 15L-15 9M12 16L19 9", null, 3, paper);
        shape("M-8 43L0 35 8 43 4 51H-4Z", red, 0);
      });
      break;
    case "charades":
      for (const happy of [false, true]) {
        tilt(happy ? 121 : 77, happy ? 72 : 54, happy ? 16 : -18, () => {
          shape("M-35 -31Q0 -16 35 -31L31 5Q28 29 0 40Q-28 29 -31 5Z", happy ? paper : gold);
          face(happy);
          if (!happy) shape("M-22 2Q-33 14 -22 15Q-14 15 -22 2Z", "#75ccff", 2);
          else {
            oval(-21, 6, 6, 3.5, "#ff977a");
            oval(21, 6, 6, 3.5, "#ff977a");
          }
        });
      }
      break;
    case "raaz":
      tilt(100, 70, -10, () => {
        shape("M-50 -9L-6 -44Q0 -49 6 -44L50 -9V32H-50Z", "#26b69c");
        shape("M-38 7V-27H38V7Z", paper);
        shape("M-23 -16H22M-23 -7H11", null, 3);
        shape("M-50 -9L0 17 50 -9V34H-50Z", paper);
        shape("M-50 34L0 5 50 34Z", "#ffeaba");
        oval(0, 12, 15, 15, red, 3);
        oval(0, 9, 4, 4, ink);
        shape("M0 10L-4 20H4Z", ink, 0);
      });
      break;
    case "fake":
      tilt(94, 65, -18, () => {
        shape("M42 20C35 7 11 22 12 37C13 57 -48 43 -49 3C-53 -55 41 -59 49 -6Q52 19 42 20Z", paper);
        oval(-21, 12, 9, 11, colors.fake, 3);
        for (const [x, y, fill] of [[-32,-9,red],[-12,-24,gold],[13,-24,"#48cbb1"],[32,-8,"#8669dd"]]) {
          oval(x, y, 8, 8, fill, 2.5);
        }
      });
      tilt(120, 71, 37, () => {
        shape("M-6 -21H6L4 43Q0 60 -4 43Z", gold);
        shape("M-6 -15Q-22 -25 1 -56Q1 -45 11 -33Q18 -21 6 -15Z", ink);
        shape("M-6 -15L6 -15V-3H-6Z", paper);
        shape("M-11 -29Q-10 -40 1 -56L8 -38Q3 -29 -11 -29Z", red, 0);
      });
      break;
    case "mafia":
      oval(112, 62, 47, 47, "#ffe793", 3);
      shape("M47 105V65H60V51H74V86H128V55H138V42H147V60H157V105Z", "#7362bf");
      shape("M57 114Q60 90 83 84L80 49H119L116 84Q140 90 143 114Z", ink);
      shape("M77 52L84 26Q87 21 99 28L111 22Q117 21 119 27L126 53Z", ink);
      shape("M81 41H122L125 49H78Z", red, 0);
      shape("M59 55Q94 45 140 53Q115 61 59 55Z", ink);
      shape("M85 62L97 67Q86 71 85 62M115 62L103 67Q114 71 115 62M82 86L100 95 118 86 100 113Z", paper, 0);
      shape("M95 96H105L102 101 105 109 100 114 95 109 98 101Z", red, 0);
      break;
    case "truths":
      card(77, 62, -17, gold, () => face(false));
      card(121, 71, 13, paper, () => face(true));
      break;
    case "names":
      tilt(95, 66, -9, () => {
        shape("M-37 -42H37V43H-37Z", paper);
        shape("M-35 -20H35M-35 -1H35M-35 17H35M-12 -40V41M12 -40V41", null, 2, "#66a0d7");
        shape("M-24 -48V-36M0 -48V-36M24 -48V-36", null, 5);
        shape("M-30 -12L-25 -7 -19 -15M-7 -12L-2 -7 5 -15M-30 7L-25 12 -19 4", null, 3);
      });
      tilt(132, 72, 32, () => {
        shape("M-8 -42H8V24L0 42 -8 24Z", gold);
        shape("M-8 -42H8V-30H-8Z", red);
        shape("M-8 24H8L0 42Z", paper);
      });
      break;
    case "dare":
      tilt(101, 63, 24, () => {
        shape("M-18 -1H18L10 50H-10Z", "#ab9aff");
        oval(0,-16,29,29,ink,3);
        shape("M-19 -22H19M-16 -12H16M-12 -32H12", null, 3, paper);
        shape("M-16 8H16M0 20V28", null, 4);
      });
      shape("M57 42L45 31M67 30L61 15M148 65L160 70", null, 4);
      break;
    case "who":
      oval(100, 72, 37, 39, paper, 3);
      tilt(100,78,0, () => face(true));
      card(99, 38, -7, gold, () => {
        shape("M-11 -12C-11 -29 17 -26 11 -10Q9 -5 0 0V6", null, 7);
        oval(0,19,4,4,ink);
      });
      break;
    case "taboo":
      shape("M52 32H148Q157 32 157 43V81Q157 91 146 91H104L78 108V91H52Q42 91 42 81V42Q42 32 52 32Z", paper);
      for (const x of [74,100,126]) oval(x,61,6,6,ink);
      oval(100,63,45,45,null,12);
      shape("M69 32L131 94", null, 12);
      shape("M69 32L131 94", null, 7, red);
      shape("M100 18A45 45 0 1 1 99.9 18", null, 7, red);
      break;
    case "rps":
      card(82, 59, -14, paper, () => shape("M-15 -19H13M-15 -9H13", null, 3));
      shape("M46 96L55 74 75 66 93 86 90 105 61 107Z", "#aaa2c9");
      shape("M120 79L108 23Q120 28 129 62L150 24Q154 37 129 81Z", paper);
      oval(118,91,12,15,red,3);
      oval(143,89,12,15,red,3);
      oval(129,68,4,4,ink);
      break;
    case "xo":
      tilt(100,66,-10, () => {
        shape("M-16 -46V46M16 -46V46M-47 -16H47M-47 16H47", null, 4);
        for (const p of [-32,0,32]) {
          tilt(p,p,0, () => shape("M-9 -9L9 9M9 -9L-9 9", null, 7, "#db4120"));
        }
        for (const [x,y] of [[0,-32],[32,0],[-32,32]]) oval(x,y,10,10,paper,4);
      });
      break;
    case "number":
      card(74,58,-14,gold, () => shape("M-13 -16H13L-6 18", null, 8));
      card(124,72,12,paper, () => shape("M-12 -9C-12 -24 13 -25 13 -10C13 -2 -12 7 -12 18H14", null, 8));
      break;
    case "quiz":
      tilt(98,66,12, () => {
        shape("M-15 27C-16 9 -34 11 -34 -13A34 34 0 1 1 34 -13C34 11 16 9 15 27Z", paper);
        shape("M-14 27H14V42L7 49H-7L-14 42Z", "#b6a7fc");
        shape("M-13 36H13M-5 25L-12 0 0 7 12 0 5 25", null, 3);
        oval(-12,-14,3,6,ink);
        oval(12,-14,3,6,ink);
        shape("M-4 -9Q0 -4 4 -9M-43 -22L-54 -26M43 -22L54 -26M-39 6L-50 11M39 6L50 11", null, 3);
      });
      break;
  }
}

function gameCard(game) {
  const button = document.createElement("button");
  button.className = "game";
  button.style.setProperty("--paint", colors[game.k]);
  button.setAttribute("aria-haspopup", "dialog");
  button.onclick = () => openGame(game);

  const canvas = document.createElement("canvas");
  canvas.width = 600;
  canvas.height = 390;
  canvas.setAttribute("aria-hidden", "true");
  paint(canvas, game.k);

  const caption = document.createElement("span");
  caption.className = "caption";
  const text = document.createElement("span");
  const title = document.createElement("strong");
  title.textContent = nameOf(game);
  const range = document.createElement("small");
  range.textContent = game.low === game.high
    ? playerCount(game.low)
    : digits(game.low) + tr(" تا ", "–") + playerCount(game.high);
  text.append(title, range);
  const arrow = document.createElement("span");
  arrow.className = "arrow";
  caption.append(text, arrow);
  button.append(canvas, caption);
  return button;
}

function rulesFor(game) {
  if (game.k === "raaz") return tr("یک راز غیرحساس بنویس. بقیه صاحبش را حدس می‌زنند. روی راز خودت رد کن. در پایان نام و متن همه مشخص می‌شود.", "Share a harmless secret. Guess each author and skip your own. Names and statements are revealed at the end.");
  return game[tr("fa", "en")][1];
}

function details(game) {
  el("current").textContent = nameOf(game);
  el("summary").textContent = playerCount(players()) + " · " +
    (mode === "live" ? tr("حضوری", "Together") : tr("آنلاین", "Online"));
  el("hint").textContent = rulesFor(game);
  el("tip").textContent = game.k === "charades" && mode === "online"
    ? tr("برای دیدن اجرا تماس تصویری بگیرید. حدس‌ها را همین‌جا بنویسید.", "Use a video call for the performance. Enter guesses here.")
    : "";
  el("feedback").textContent = "";
  el("go").textContent = tr("ساخت روم", "Create room");
  el("close").setAttribute("aria-label", tr("بستن", "Close"));
}

function openGame(game) {
  selected = game.k;
  details(game);
  el("cover").style.setProperty("--paint", colors[selected]);
  paint(el("art"), selected);
  el("sheet").showModal();
  el("sheet").scrollTop = 0;
  backButton?.show();
}

function renderGames() {
  const games = options();
  el("count").textContent = playerCount(players());
  el("minus").disabled = players() === 1;
  el("plus").disabled = players() === 20;
  el("title").textContent = digits(games.length) + tr(" بازی برای شما", games.length === 1 ? " game for you" : " games for you");
  el("roll").hidden = games.length < 2;
  el("list").replaceChildren(...games.map(gameCard));
}

function renderMode() {
  for (const id of ["live", "online"]) {
    el(id).setAttribute("aria-pressed", String(mode === id));
  }
  const game = options().find(item => item.k === selected);
  if (game) details(game);
}

function renderLanguage() {
  document.documentElement.lang = tr("fa", "en");
  document.documentElement.dir = tr("rtl", "ltr");
  el("language").textContent = tr("EN", "فا");
  el("lang").setAttribute("aria-label", tr("English", "فارسی"));
  el("together").textContent = tr("حضوری", "Together");
  el("remote").textContent = tr("آنلاین", "Online");
  el("heading").textContent = tr("چی بازی کنیم؟", "What shall we play?");
  el("random").textContent = tr("شانسی", "Surprise me");
  el("plus").setAttribute("aria-label", tr("یک نفر بیشتر", "Add one player"));
  el("minus").setAttribute("aria-label", tr("یک نفر کمتر", "Remove one player"));
  el("size").setAttribute("aria-label", tr("تعداد بازیکن‌ها", "Players"));
  const count = players() || 4;
  const choices = [];
  for (let n = 1; n <= 20; n++) {
    const option = document.createElement("option");
    option.value = n;
    option.textContent = playerCount(n);
    choices.push(option);
  }
  el("size").replaceChildren(...choices);
  el("size").value = count;
  renderMode();
  renderGames();
}

function changeCount(n) {
  el("size").value = Math.max(1, Math.min(20, n));
  renderGames();
}

el("size").onchange = renderGames;
el("plus").onclick = () => changeCount(players() + 1);
el("minus").onclick = () => changeCount(players() - 1);
el("lang").onclick = () => {
  en = !en;
  renderLanguage();
};
for (const id of ["live", "online"]) {
  el(id).onclick = () => {
    mode = id;
    renderMode();
  };
}
el("roll").onclick = () => {
  const games = options().filter(game => game.k !== selected);
  if (games.length) openGame(games[Math.floor(Math.random() * games.length)]);
};

const closeGame = () => el("sheet").close();
el("close").onclick = closeGame;
el("sheet").onclick = event => {
  if (event.target === el("sheet")) closeGame();
};
el("sheet").onclose = () => { if (el("room").hidden) backButton?.hide(); };

renderLanguage();
tg?.ready();
tg?.expand?.();
