// Only the signed inline launch talks to the same-origin room service.
{
  const panel = el("room");
  const status = el("status");
  const gameByKey = key => catalog.find(game => game.k === key);
  let current = null;
  let saving = false;
  let version = 0;
  let pollTimer;
  let creation = null;
  let savedRooms = [];
  let offline = false;

  function node(tag, text, className = "") {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    element.className = className;
    return element;
  }

  function button(label, handler, className = "") {
    const item = node("button", label, className);
    item.type = "button";
    item.onclick = handler;
    return item;
  }

  function block(title, folded = false) {
    const section = node(folded ? "details" : "section", "", "roomBox");
    if (title) section.append(node(folded ? "summary" : "h2", title));
    panel.append(section);
    return section;
  }

  const account = el("account");
  const tabs = ["games", "rank", "guide", "profile"];
  const invited = new URLSearchParams(location.search).get("room");
  let page = "games";
  let profile = null;
  let support = "";
  let days = 7;

  function selectTab(next) {
    page = next;
    el("lang").hidden = false;
    el("tabs").hidden = false;
    el("browse").hidden = page !== "games";
    account.hidden = page === "games";
    account.replaceChildren();
    for (const id of tabs) {
      el(id + "Tab").setAttribute("aria-current", page === id ? "page" : "false");
    }
    if (page === "games") backButton?.hide();
    else backButton?.show();
    window.scrollTo(0, 0);
  }

  function illustration(key) {
    const canvas = node("canvas");
    canvas.width = 600;
    canvas.height = 390;
    canvas.setAttribute("aria-hidden", "true");
    canvas.style.setProperty("--paint", colors[key]);
    paint(canvas, key);
    return canvas;
  }

  function box(title, fold = false) {
    const section = node(fold ? "details" : "section", "", "roomBox");
    if (title) section.append(node(fold ? "summary" : "h2", title));
    account.append(section);
    return section;
  }

  function choices(values, active, change) {
    const row = node("div", "", "choice");
    for (const [value, title] of values) {
      const item = button(title, () => {
        for (const option of row.children) option.setAttribute("aria-pressed", String(item === option));
        change(value);
      }, "pill");
      item.setAttribute("aria-pressed", String(active === value));
      row.append(item);
    }
    return row;
  }

  function editProfile() {
    const first = !profile.name;
    let avatar = profile.avatar || "spy";
    let language = tr("fa", "en");
    selectTab("profile");
    el("lang").hidden = !first;
    if (first) {
      el("tabs").hidden = true;
      backButton?.hide();
    }
    const card = box(first ? tr("توی بازی چی صدات کنیم؟", "What should we call you?") : tr("ویرایش پروفایل", "Edit profile"));
    const form = node("form");
    const label = node("label", tr("نام نمایشی", "Display name"));
    const input = field(tr("نام یا لقب", "Name or nickname"), 24);
    input.value = profile.name || (tg?.initDataUnsafe?.user?.first_name || "").slice(0, 24);
    label.append(input);
    form.append(label, node("p", tr("این نام در بازی و جدول امتیازها دیده می‌شه.", "Players see this name in rooms and rankings."), "muted"));
    form.append(choices([["fa", "فارسی"], ["en", "English"]], language, value => { language = value; }));
    const avatars = node("div", "", "avatars");
    for (const game of catalog) {
      const item = button("", () => {
        avatar = game.k;
        for (const option of avatars.children) option.setAttribute("aria-pressed", String(option === item));
      });
      item.setAttribute("aria-label", nameOf(game));
      item.setAttribute("aria-pressed", String(avatar === game.k));
      item.style.setProperty("--paint", colors[game.k]);
      item.append(illustration(game.k));
      avatars.append(item);
    }
    const save = node("button", first ? tr("ورود به بازی‌ها", "Start playing") : tr("ذخیره", "Save"), "action");
    form.append(node("h3", tr("تصویر بازیکن", "Player icon")), avatars, save);
    if (!first) form.append(button(tr("انصراف", "Cancel"), showProfile, "pill light"));
    form.onsubmit = event => {
      event.preventDefault();
      request({op: "save_profile", name: input.value.trim(), lang: language, avatar});
    };
    card.append(form);
  }

  function showProfile() {
    selectTab("profile");
    const {name, avatar, points, wins, losses, draws, streak, best, recent} = profile;
    const total = wins + losses + draws;
    const card = node("section", "", "playerCard");
    card.style.setProperty("--paint", colors[avatar]);
    const line = node("div", "", "roomLine");
    const info = node("div", "", "intro");
    info.append(node("h1", name), node("strong", tr("سطح ", "Level ") + digits(1 + Math.floor(points / 30)) + " · " + digits(points) + tr(" امتیاز", " pts")));
    line.append(info, illustration(avatar));
    const progress = node("progress");
    progress.max = 30;
    progress.value = points % 30;
    progress.setAttribute("aria-label", tr("پیشرفت سطح", "Level progress"));
    card.append(line, progress, node("small", digits(30 - points % 30) + tr(" امتیاز تا سطح بعد", " pts to next level")),
      button(tr("ویرایش پروفایل", "Edit profile"), editProfile, "pill light"));
    const grid = node("div", "", "scoreGrid");
    const rate = total ? digits(Math.round(100 * wins / total)) + tr("٪", "%") : "—";
    for (const [value, title] of [[digits(wins), tr("برد", "Wins")], [digits(draws), tr("مساوی", "Draws")],
      [digits(losses), tr("باخت", "Losses")], [rate, tr("درصد برد", "Win rate")],
      [digits(streak), tr("برد پیاپی", "Win streak")], [digits(best), tr("بهترین رکورد", "Best streak")]]) {
      const tile = node("div");
      tile.append(node("strong", value), title);
      grid.append(tile);
    }
    account.append(card, grid);
    const badges = box(tr("نشان‌ها", "Badges"));
    const strip = node("div", "", "badgeStrip");
    for (const [threshold, icon] of [[1, "🥉"], [5, "🥈"], [10, "🥇"]]) {
      if (wins >= threshold) strip.append(node("span", icon + " " + digits(threshold) + tr(" برد", threshold === 1 ? " win" : " wins")));
    }
    if (best >= 3) strip.append(node("span", tr("🔥 سه برد پیاپی", "🔥 Three in a row")));
    if (!strip.children.length) strip.append(node("p", tr("با اولین برد، نشان برنز می‌گیری.", "Win your first game for a bronze medal."), "muted"));
    badges.append(strip);
    const history = box(tr("آخرین بازی‌های امتیازی", "Recent ranked games"));
    if (!recent.length) history.append(node("p", tr("بعد از اولین بازی امتیازی، نتیجه‌ات اینجا می‌آد.", "Your first ranked result will appear here."), "muted"));
    for (const match of recent) {
      const game = gameByKey(match.game);
      if (!game) continue;
      const row = node("div", "", "rankLine");
      const content = node("div");
      const outcome = {W: tr("برد", "Win"), L: tr("باخت", "Loss"), D: tr("مساوی", "Draw")};
      const place = match.in_group ? tr("گروه", "Group") : tr("روم خصوصی", "Private");
      const date = new Date(match.at * 1000).toLocaleDateString(tr("fa-IR", "en-GB"));
      content.append(node("strong", nameOf(game)), node("p", place + " · " + date, "muted"));
      row.append(illustration(match.game), content, node("strong", outcome[match.outcome] + " · " + digits(match.points), match.outcome === "W" ? "won" : match.outcome === "L" ? "lost" : ""));
      history.append(row);
    }
  }

  function showRank(result) {
    selectTab("rank");
    days = result.days;
    account.append(node("h1", tr("رتبه‌بندی سراسری", "Leaderboard")));
    const board = box();
    board.append(choices([[7, tr("۷ روز اخیر", "Last 7 days")], [30, tr("۳۰ روز اخیر", "Last 30 days")]], days, period => request({op: "ranking", days: period})));
    if (!result.ranking.length) board.append(node("p", tr("هنوز در این بازه امتیازی ثبت نشده.", "No scores for this period yet.")));
    for (const player of result.ranking) {
      const row = node("div", "", player.me ? "rankLine me" : "rankLine");
      const content = node("div");
      const me = player.me ? tr(" (تو)", " (you)") : "";
      content.append(node("strong", player.name + me), node("p", digits(player.games) + tr(" بازی", " played"), "muted"));
      const medal = ["🥇", "🥈", "🥉"][player.place - 1] || digits(player.place);
      row.append(node("span", medal, "place"), illustration(player.avatar || "spy"), content, node("strong", digits(player.points) + tr(" امتیاز", " pts")));
      board.append(row);
    }
    board.append(node("p", tr("برد ۳ امتیاز و مساوی ۱ امتیاز داره. در امتیاز برابر، تعداد بازی کمتر اولویت داره.", "Wins earn 3 points and draws earn 1. Fewer games break a points tie."), "muted"));
  }

  function showGuide() {
    selectTab("guide");
    account.append(node("h1", tr("راهنمای بازی‌ها", "How to play")));
    const intro = box(tr("ساخت و ورود به روم", "Create or join"));
    intro.append(node("p", tr("تعداد نفرات رو انتخاب کن، روی کارت بازی بزن و کد شش‌حرفی رو به دوستات بده. هر نفر با حساب خودش از «ورود با کد» وارد می‌شه. میزبان شروع رو می‌زنه.", "Pick a player count and a game. Share the six-character code. Each friend uses Join by code on their own account. The host starts the game.")));
    intro.append(node("p", tr("نقش و رأی مخفی توی «فقط برای تو» قرار داره. با «بازی‌ها» می‌تونی بدون ترک روم به فهرست برگردی. برای ادامه، «روم‌های من» رو بزن.", "Open For your eyes only for roles and voting. Games returns to the list without leaving. Resume via My rooms.")));
    const group = box(tr("بازی در گروه تلگرام", "Telegram groups"), true);
    group.append(node("p", tr("ربات رو به گروه اضافه کن و /play بزن. برای بازی‌های نقش‌دار، هر نفر «فعال‌سازی پیام خصوصی» رو بزنه. برای بازیابی کارت از /rooms و برای جدول گروه از /rank استفاده کن.", "Add the bot to your group and use /play. For secret roles each player enables private messages. Use /rooms to refresh a card and /rank for group scores.")));
    const points = box(tr("امتیاز و سطح", "Points and levels"), true);
    points.append(node("p", tr("هر ۳۰ امتیاز یک سطحه. برد ۳، مساوی ۱ و باخت صفر امتیاز داره. تمرین تک‌نفره و جرئت یا حقیقت امتیازی ندارن.", "Gain one level every 30 points. Wins earn 3, draws 1 and losses 0. Solo practice and Truth or Dare are unranked.")));
    for (const game of catalog) {
      const guide = box(nameOf(game) + " · " + (game.low === game.high ? playerCount(game.low) : digits(game.low) + tr(" تا ", "–") + playerCount(game.high)), true);
      guide.append(node("p", rulesFor(game)));
      if (game.k === "charades") guide.append(node("p", tr("برای اجرای آنلاین از تماس تصویری استفاده کنید.", "Use a video call for remote acting.")));
      if (game.k === "fake") guide.append(node("p", tr("روی تخته یک خط بکش تا نوبت خودکار عوض بشه.", "Draw a stroke on the board to pass your turn.")));
    }
    if (/^[A-Za-z0-9_]{5,32}$/.test(support)) {
      const link = node("a", tr("پشتیبانی تلگرام", "Telegram support"), "pill light");
      link.href = "https://t.me/" + support;
      account.append(link);
    }
  }

  function profileResponse(data) {
    const first = !profile?.name;
    profile = data.profile;
    support = data.support;
    if (profile.lang && en !== (profile.lang === "en")) {
      en = profile.lang === "en";
      renderLanguage();
      labels();
    }
    if (!profile.name) return editProfile();
    if (first) {
      home();
      if (invited) return request({op: "join", key: invited});
    } else showProfile();
  }

  function labels() {
    el("gamesLabel").textContent = tr("بازی‌ها", "Games");
    el("rankLabel").textContent = tr("رتبه‌بندی", "Ranking");
    el("guideLabel").textContent = tr("راهنما", "Guide");
    el("profileLabel").textContent = tr("پروفایل", "Profile");
    el("roomMenu").hidden = false;
    el("joinToggle").textContent = tr("ورود با کد", "Join by code");
    el("resume").textContent = tr("روم‌های من", "My rooms");
    el("roomCode").placeholder = tr("کد روم", "Room code");
    el("roomCode").setAttribute("aria-label", el("roomCode").placeholder);
    el("enter").textContent = tr("ورود", "Join");
    el("go").textContent = tr("ساخت روم", "Create room");
  }

  function showSaved(rooms) {
    savedRooms = rooms;
    const saved = el("saved");
    saved.hidden = false;
    saved.replaceChildren(node("h2", tr("روم‌های من", "My rooms")));
    if (!rooms.length) saved.append(node("p", tr("هنوز رومی نداری.", "No rooms yet."), "muted"));
    for (const room of rooms) {
      const phase = room.phase === "finished" ? tr("نتیجه", "Result") :
        room.phase === "lobby" ? tr("لابی", "Lobby") : tr("ادامه", "Resume");
      const label = [nameOf(gameByKey(room.game)), room.key, phase].join(" · ");
      saved.append(button(label, () => request({op: "state", key: room.key})));
    }
  }

  function home() {
    version++;
    clearTimeout(pollTimer);
    current = null;
    selectTab("games");
    panel.hidden = true;
    panel.replaceChildren();
    el("browse").hidden = false;
    el("lang").hidden = false;
    el("saved").hidden = true;
    el("join").hidden = true;
    status.textContent = "";
    backButton?.hide();
    window.scrollTo(0, 0);
  }

  function schedule() {
    clearTimeout(pollTimer);
    if (current && !document.hidden) {
      pollTimer = setTimeout(() => request({op: "state", key: current.key}, true), 1800);
    }
  }

  async function request(data, poll = false) {
    if (saving) return;
    if (!poll) {
      saving = true;
      status.textContent = "";
      el("feedback").textContent = "";
      el("go").disabled = true;
      el("lang").disabled = true;
      clearTimeout(pollTimer);
    }
    const ticket = ++version;
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      if (!tg?.initData) throw new Error("auth");
      const response = await fetch("/api/room", {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-Telegram-Init-Data": tg.initData},
        body: JSON.stringify(data), signal: controller.signal, redirect: "error", cache: "no-store"
      });
      if (response.status === 401) throw new Error("auth");
      if (!response.ok) throw new Error("network");
      const room = await response.json();
      if (ticket !== version) return;
      if (offline) status.textContent = "";
      offline = false;
      if (room.error) {
        (el("sheet").open ? el("feedback") : status).textContent = room.error;
        return;
      }
      if (data.op === "language") {
        profile.lang = room.lang;
        if (page === "rank") {
          saving = false;
          request({op: "ranking", days});
        }
      } else if (room.profile) {
        saving = false;
        profileResponse(room);
      } else if (room.ranking) {
        showRank(room);
      } else if (room.gone) {
        home();
        if (!["leave", "close"].includes(data.op)) {
          status.textContent = tr("روم در دسترس نیست. کد را بررسی کن.", "Room unavailable. Check the code.");
        }
      } else if (room.rooms) {
        showSaved(room.rooms);
      } else {
        if (el("sheet").open) closeGame();
        if (data.op === "create") creation = null;
        if (data.op === "chat" && el("message")) el("message").value = "";
        update(room);
      }
    } catch (error) {
      if (ticket !== version) return;
      offline = true;
      const auth = error.message === "auth";
      (el("sheet").open ? el("feedback") : status).textContent = auth
        ? tr("از دکمهٔ «ورود به بازی» در پیام جدید /start وارد شو.", "Open Play now in a fresh /start message.")
        : tr("ارتباط با روم قطع شد. دوباره تلاش کن.", "Room connection lost. Please retry.");
    } finally {
      clearTimeout(timeout);
      if (!poll) {
        saving = false;
        el("go").disabled = false;
        el("lang").disabled = false;
      }
      if (ticket === version) schedule();
    }
  }

  function act(op, extra = {}) {
    if (current) request({op, key: current.key, rev: current.rev, ...extra});
  }

  function moveButtons(parent, room, rows, op) {
    if (!rows.some(row => row.length)) return;
    const grid = node("div", "", room.game === "xo" ? "board" : "actions");
    if (room.game === "xo") grid.dir = "ltr";
    rows.forEach((row, i) => row.forEach(({label, disabled}, j) => {
      const item = button(label, () => act(op, {row: i, col: j}));
      item.disabled = disabled;
      if (label === "▫️") item.setAttribute("aria-label", tr("خانهٔ ", "Cell ") + digits(i * 3 + j + 1));
      grid.append(item);
    }));
    parent.append(grid);
  }

  function field(placeholder, limit) {
    const input = node("input");
    input.placeholder = placeholder;
    input.setAttribute("aria-label", placeholder);
    input.autocomplete = "off";
    input.maxLength = limit;
    input.required = true;
    return input;
  }

  function entry(parent, room) {
    const form = node("form");
    const captions = {
      names: tr(["اسم", "شهر", "خوراکی"], ["Name", "City", "Food"]),
      truths: tr(["واقعیت اول", "واقعیت دوم", "دروغ"], ["First fact", "Second fact", "Lie"]),
      raaz: [tr("راز تو", "Your secret")],
      number: [tr("عدد پیشنهادی", "Your number")]
    };
    const limits = {names: 24, truths: 120, raaz: 180, number: 4};
    const prompts = captions[room.game] || [tr("حدس تو", "Your guess")];
    const fields = prompts.map(prompt => field(prompt, limits[room.game] || 100));
    if (room.input === "number") fields[0].inputMode = "numeric";
    const submit = node("button", tr("ثبت پاسخ", "Submit"), "strong wide");
    form.append(...fields, submit);
    form.onsubmit = event => {
      event.preventDefault();
      act("submit", {arg: fields.map(input => input.value.trim()).join(" | ")});
    };
    parent.append(form);
  }

  function drawing(room) {
    const area = block(room.draw ? tr("یک خط بکش تا نوبت رد بشه", "Draw one stroke to pass") : tr("نقاشی مشترک", "Shared sketch"));
    const canvas = node("canvas", "", room.draw ? "enabled" : "");
    canvas.id = "drawing";
    canvas.width = 800;
    canvas.height = 600;
    area.append(canvas);
    const ctx = canvas.getContext("2d");
    ctx.lineWidth = 5;
    ctx.strokeStyle = "#232035";
    ctx.lineCap = ctx.lineJoin = "round";
    function stroke(points) {
      ctx.beginPath();
      for (let i = 0; i < points.length; i += 2) {
        ctx.lineTo(points[i] * .8, points[i + 1] * .6);
      }
      ctx.stroke();
    }
    function repaint() {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      room.lines.forEach(stroke);
    }
    repaint();
    if (!room.draw) return;
    let points = [];
    const unit = n => Math.max(0, Math.min(1000, Math.round(n * 1000)));
    function add(event) {
      const rect = canvas.getBoundingClientRect();
      points.push(unit((event.clientX - rect.left) / rect.width), unit((event.clientY - rect.top) / rect.height));
      if (points.length > 256) points = points.filter((_, i) => i % 4 < 2);
    }
    canvas.onpointerdown = event => {
      if (!event.isPrimary || saving) return;
      canvas.setPointerCapture(event.pointerId);
      repaint();
      points = [];
      add(event);
    };
    canvas.onpointermove = event => {
      if (!points.length || !event.isPrimary) return;
      add(event);
      stroke(points.slice(-4));
    };
    canvas.onpointercancel = () => { points = []; repaint(); };
    canvas.onpointerup = event => {
      if (!points.length || !event.isPrimary) return;
      add(event);
      act("draw", {points});
      points = [];
    };
  }

  function messages(rows) {
    const log = el("chatLog");
    if (!log) return;
    const wasBottom = log.scrollTop + log.clientHeight >= log.scrollHeight - 15;
    log.replaceChildren(...rows.map(([name, text]) => node("p", name + " · " + text)));
    if (wasBottom) log.scrollTop = log.scrollHeight;
  }

  function chat(room) {
    const section = block(tr("گفت‌وگوی روم", "Room chat"));
    const log = node("div", "", "messages");
    log.id = "chatLog";
    const form = node("form", "", "strip");
    const input = field(tr("پیام برای همه", "Message everyone"), 280);
    input.id = "message";
    form.append(input, node("button", tr("ارسال", "Send"), "strong"));
    form.onsubmit = event => {
      event.preventDefault();
      act("chat", {arg: input.value});
    };
    section.append(log, form);
    messages(room.chat);
  }

  function manage(room) {
    const section = block(tr("مدیریت روم", "Manage room"), true);
    function picker(title, values, active, op) {
      const line = node("label", title, "roomLine");
      const select = node("select");
      for (const [value, text] of values) {
        const option = node("option", text);
        option.value = value;
        select.append(option);
      }
      select.value = active;
      select.onchange = () => act(op, {arg: select.value});
      line.append(select);
      section.append(line);
    }
    picker(tr("زمان هر مرحله", "Timer"), [0,30,60,120,300].map(n =>
      [n, n ? digits(n) + tr(" ثانیه", "s") : tr("خاموش", "Off")]), room.seconds, "timer");
    if (room.phase === "lobby") {
      const games = catalog.filter(g => g.high >= room.players.length);
      picker(tr("تغییر بازی", "Change game"), games.map(g => [g.k, nameOf(g)]), room.game, "switch");
    }
    room.players.forEach((player, seat) => {
      if (player.me) return;
      const row = node("div", "", "roomLine");
      row.append(node("span", player.name),
        button(tr("میزبان شود", "Make host"), () => confirmAction("host", {seat}, player.name)),
        button(tr("حذف", "Remove"), () => confirmAction("kick", {seat}, player.name), "danger"));
      section.append(row);
    });
    if (room.phase !== "lobby") section.append(button(tr("بازگشت به لابی", "Return to lobby"), () => confirmAction("back"), "wide"));
    section.append(button(tr("بستن روم", "Close room"), () => confirmAction("close"), "wide danger"));
  }

  function confirmAction(op, extra = {}, name = "") {
    const labels = {
      leave: tr("از روم خارج می‌شی؟", "Leave this room?"),
      close: tr("روم برای همه بسته بشه؟", "Close for everyone?"),
      back: tr("به لابی برگردیم؟", "Reset to lobby?"),
      kick: tr("حذف بازیکن؟ ", "Remove player? ") + name,
      host: tr("انتقال میزبانی؟ ", "Change host? ") + name
    };
    const warn = op !== "host" && !["finished", "lobby"].includes(current.phase);
    const question = labels[op] + (warn ? tr(" دست فعلی بدون امتیاز تمام می‌شه.", " The round will end unscored.") : "");
    if (window.confirm(question)) act(op, extra);
  }

  function tick() {
    if (!current?.deadline || !el("clock")) return;
    const left = Math.max(0, Math.ceil(current.deadline - Date.now() / 1000));
    el("clock").textContent = "⏱ " + digits(left);
  }

  function renderRoom(room) {
    panel.replaceChildren();
    const top = node("div", "", "roomTop");
    const clock = node("span", "", "countdown");
    clock.id = "clock";
    top.append(button(tr("بازی‌ها", "Games"), home), clock,
      button(tr("خروج از روم", "Leave"), () => confirmAction("leave"), "danger"));
    panel.append(top);
    tick();
    const ticket = node("div", "", "ticket roomLine");
    ticket.style.setProperty("--paint", colors[room.game]);
    const art = node("canvas");
    art.width = 600;
    art.height = 390;
    art.setAttribute("aria-hidden", "true");
    paint(art, room.game);
    const summary = node("div");
    summary.append(node("h1", nameOf(gameByKey(room.game))),
      node("p", (room.mode === "live" ? tr("حضوری", "Together") : tr("آنلاین", "Online")) +
        " · " + digits(room.players.length) + "/" + digits(room.seats)));
    ticket.append(summary, art);
    panel.append(ticket);
    if (room.notice) panel.append(node("p", room.notice, "success"));
    if (room.phase === "finished") {
      const end = block(tr("نتیجهٔ بازی", "Results"));
      end.append(node("p", room.result));
      if (room.winners.length) end.append(node("p", "🏆 " + room.winners.join(" · "), "success"));
      const again = button((room.ready ? tr("منتظر بقیه", "Waiting") : tr("دوباره بازی کنیم", "Play again")) +
        " · " + digits(room.replay) + "/" + digits(room.players.length), () => act("again"), "strong wide");
      again.disabled = room.ready;
      end.append(again);
    } else if (room.phase !== "lobby") {
      const play = block();
      play.append(node("p", room.text));
      moveButtons(play, room, room.rows, "move");
      if (room.input) entry(play, room);
      if (room.submitted) play.append(node("p", tr("ثبت شد ✓", "Submitted ✓"), "success"));
      if (room.secret || room.private.length) {
        const personal = block(tr("فقط برای تو", "For your eyes only"), true);
        personal.classList.add("private");
        personal.append(node("p", room.secret));
        moveButtons(personal, room, room.private, "dm");
      }
      if (room.lines) drawing(room);
      if (room.chat) chat(room);
    }
    const lobby = room.phase === "lobby";
    const people = block(tr("بازیکن‌ها", "Players"), !lobby);
    if (lobby) {
      const code = button(room.key, async () => {
        try {
          await navigator.clipboard.writeText(room.key);
          status.textContent = tr("کد روم کپی شد.", "Code copied.");
        } catch { status.textContent = room.key; }
      }, "code");
      const line = node("div", "", "roomLine");
      line.append(node("span", tr("کد دعوت دوستان", "Invite code")), code);
      people.append(line);
    }
    const seats = node("div", "", "seats");
    for (const player of room.players) {
      seats.append(node("span", (player.host ? "👑 " : "") + player.name + (player.me ? tr(" (تو)", " (you)") : ""), player.me ? "me" : ""));
    }
    people.append(seats);
    if (lobby) {
      const missing = gameByKey(room.game).low - room.players.length;
      if (missing > 0) people.append(node("p", tr("حداقل " + digits(missing) + " نفر دیگه لازم داریم.", "Need " + missing + " more."), "muted"));
      if (room.host) {
        const start = button(tr("شروع بازی", "Start game"), () => act("start"), "strong wide");
        start.disabled = missing > 0;
        people.append(start);
      } else people.append(node("p", tr("منتظر شروع بازی توسط میزبان", "Waiting for host"), "muted"));
    }
    if (room.host) manage(room);
  }

  function update(room) {
    const previous = current;
    current = room;
    if (previous && JSON.stringify(previous) === JSON.stringify(room)) return;
    if (previous && previous.rev !== room.rev) status.textContent = "";
    const sameStep = previous && previous.key === room.key && previous.rev === room.rev;
    if (sameStep && room.chat && JSON.stringify({...previous, chat: room.chat}) === JSON.stringify(room)) {
      messages(room.chat);
      return;
    }
    // Other players can submit while this player is typing. Retain the form
    // and its keyboard focus when only the shared progress changes.
    if (sameStep && room.input && room.input === previous.input &&
        JSON.stringify({...previous, text: room.text, chat: room.chat}) === JSON.stringify(room)) {
      panel.querySelector(".roomBox p").textContent = room.text;
      if (room.chat) messages(room.chat);
      return;
    }
    const draft = el("message")?.value;
    const openBoxes = sameStep ? [...panel.querySelectorAll("details[open]")].map(box => box.firstChild.textContent) : [];
    el("tabs").hidden = true;
    account.hidden = true;
    el("browse").hidden = true;
    el("lang").hidden = true;
    panel.hidden = false;
    renderRoom(room);
    if (sameStep) {
      for (const box of panel.querySelectorAll("details")) box.open = openBoxes.includes(box.firstChild.textContent);
    }
    if (draft && el("message") && previous?.key === room.key) el("message").value = draft;
    if (!previous || previous.phase !== room.phase) {
      status.textContent = "";
      window.scrollTo(0, 0);
    }
    backButton?.show();
  }

  el("go").onclick = () => {
    const setup = {game: selected, mode, players: players(), lang: tr("fa", "en")};
    const signature = JSON.stringify(setup);
    if (creation?.signature !== signature) {
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      creation = {signature, id: [...bytes].map(b => b.toString(16).padStart(2, "0")).join("")};
    }
    request({op: "create", ...setup, request: creation.id});
  };
  el("joinToggle").onclick = () => {
    el("saved").hidden = true;
    el("join").hidden = !el("join").hidden;
    if (!el("join").hidden) el("roomCode").focus();
  };
  el("join").onsubmit = event => {
    event.preventDefault();
    request({op: "join", key: el("roomCode").value.trim().toUpperCase()});
  };
  el("resume").onclick = () => {
    el("join").hidden = true;
    if (el("saved").hidden) request({op: "home"});
    else el("saved").hidden = true;
  };
  el("gamesTab").onclick = home;
  el("rankTab").onclick = () => request({op: "ranking", days});
  el("guideTab").onclick = () => { home(); showGuide(); };
  el("profileTab").onclick = () => request({op: "profile"});
  el("lang").addEventListener("click", () => {
    labels();
    if (!el("saved").hidden) showSaved(savedRooms);
    if (page === "guide") showGuide();
    if (page === "profile" && !profile?.name) editProfile();
    if (page === "profile" && profile?.name) showProfile();
    if (profile?.name) request({op: "language", lang: tr("fa", "en")});
  });
  backButton?.onClick(() => el("sheet").open ? closeGame() : home());
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      clearTimeout(pollTimer);
      const personal = panel.querySelector(".private");
      if (personal) personal.open = false;
    } else if (current) request({op: "state", key: current.key}, true);
  });
  setInterval(tick, 1000);
  labels();
  selectTab("games");
  if (tg?.initData) request({op: "profile"});
}
