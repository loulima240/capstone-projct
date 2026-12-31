// The Points page, with the person's points, how to win more, the prizes and what they did. Nobody sees the
// points of somebody else.

const onDay = (day) => new Date(`${day}T12:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });

// One look for the card. A button chooses it, or puts it on the card if it is already theirs.
function lookCard(prize, data) {
  const missing = prize.cost - data.balance, has = data.balance !== null;
  const button = !has ? "" : data.look === prize.key ? "<em>On your card</em>"
    : prize.mine ? `<button class="next" data-wear="${prize.key}">Use this card</button>`
    : missing <= 0 ? `<button class="lime" data-choose="${prize.key}">Choose it</button>` : `<em>${missing} points to go</em>`;
  return `<article><div class="card look-${prize.key}"><div class="face"><i class="pball"></i><strong>${data.me ? called(data.me) : "Your name"}</strong></div></div>
    <h3>${esc(prize.name)}</h3><span>${prize.mine ? "Yours" : `${prize.cost} points`}</span>${button}</article>`;
}

// An offer as a ticket. They are not real yet, so each one says that it is an example, also after it is chosen.
function ticket(offer, data) {
  const missing = offer.cost - data.balance;
  const button = data.balance === null ? "" : offer.mine ? "<em>Yours, as an example</em>"
    : missing <= 0 ? `<button class="dark" data-choose="${offer.key}" data-cost="${offer.cost}">Choose it</button>` : `<em>${missing} points to go</em>`;
  const share = offer.mine ? 100 : Math.min(100, Math.max(0, data.balance) / offer.cost * 100);
  return `<article class="ticket"><small>Example</small><h3>${esc(offer.name)}</h3><div class="gone"><i style="width:${share}%"></i></div><p><b>${offer.cost}</b> points</p>${button}</article>`;
}

function render(root, data, on) {
  const v = data.values, has = data.balance !== null, first = { key: data.first, name: "Blue court", cost: 0, mine: true };
  const ways = [[v.open, "Open a game", "In Club, once a day.", "Club", "Open a game"], [v.join, "Take a seat in a game", "In a game that somebody else opened, once a day.", "Club", "Find a game"],
    [v.result, "Write the result", "After a game of the Club, for the player who writes it.", "Club", "See your games"]];
  root.innerHTML = `<div class="pb points">${data.problem ? `<p class="toast" role="alert">${esc(data.problem)}</p>` : ""}
  <section class="you">${menu("Points")}<div class="in youin"><div><h1>Play more,<br>win points</h1>
      <p>${has ? "Exchange them for prizes. Only you can see your points." : "With an account, you win points for getting to know the site and for playing, and exchange them for prizes."}</p>
      <div class="go">${has ? '<button class="next" data-page="Profile">See your card</button>' : '<button class="next" data-page="Welcome">Create an account</button>'}</div></div>
    <div class="purse"><b>${Math.max(0, data.balance)}</b>${data.balance === 1 ? "point" : "points"}${data.balance < 0 ? `<p>Your next ${-data.balance} points are for a game you left after using its points. Then you go up again.</p>` : ""}</div></div></section>
  <section class="ways"><div class="in" data-in><h2>How to win points.</h2>
    <p class="lead-in">Each tour shows you one page, and gives ${v.tour} points when you get to the end. See all ${Object.keys(TOURS).length} and you win ${v.all} more.</p>
    <div class="fives">${Object.entries(TOURS).map(([page, { goal, about }]) => `<button class="q" data-tour="${page}"><b>${goal}</b><span>${about}</span><em>${data.seen.includes(page) ? "Done" : `+${v.tour}`}</em></button>`).join("")}</div>
    <ul>${ways.map(([points, title, text, page, go]) => `<li><b>+${points}</b><div><strong>${title}</strong>${text}</div><button class="next" data-page="${page}">${go}</button></li>`).join("")}</ul>
    <p class="note">If you cancel a game or leave your seat, the points of that game go back.</p></div></section>
  <section class="offers"><div class="in" data-in><h2>Prizes to play for.</h2>
    <p class="lead-in"><b>These offers are examples for now.</b> No club or shop is behind them yet, so they cannot be used. They show how the points would work with real partners.</p>
    <div class="tickets">${data.offers.map((offer) => ticket(offer, data)).join("")}</div></div></section>
  <section class="prizes"><div class="in" data-in><h2>Or a new card, sooner.</h2><p class="lead-in">These you can use today. They change your card in Profile, and they are yours for good.</p>
    <div class="looks">${[first, ...data.cards].map((prize) => lookCard(prize, data)).join("")}</div></div></section>
  ${data.rows.length ? `<section class="did"><div class="in"><h2>What you did.</h2><ol>${data.rows.map((row) => `<li><b>${row.points > 0 ? "+" : "−"}${Math.abs(row.points)}</b>${esc(row.text)}<span>${onDay(row.day)}</span></li>`).join("")}</ol></div></section>` : ""}${footer()}</div>`;
  root.querySelectorAll("[data-choose]").forEach((b) => b.onclick = () => {
    if (b.dataset.cost && !b.dataset.sure) { b.dataset.sure = 1; b.textContent = `Use ${b.dataset.cost} points on an example?`; }  // they save for weeks
    else on.act({ do: "choose", prize: b.dataset.choose });
  });
  root.querySelectorAll("[data-wear]").forEach((b) => b.onclick = () => on.act({ do: "wear", look: b.dataset.wear }));
}
