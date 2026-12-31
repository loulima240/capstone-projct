// The Points page, with the person's points, how to win more, the prizes and what they did. Nobody sees the
// points of somebody else.

const onDay = (day) => new Date(`${day}T12:00`).toLocaleDateString("en-GB", { day: "numeric", month: "short" });

// One look for the card. A button chooses it, or puts it on the card if it is already theirs.
function lookCard(prize, data) {
  const missing = prize.cost - data.balance, has = data.balance !== null;
  const button = !has ? "" : data.look === prize.look ? "<em>On your card</em>"
    : prize.mine ? `<button class="next" data-wear="${prize.look}">Use this card</button>`
    : missing <= 0 ? `<button class="lime" data-choose="${prize.look}">Choose it</button>` : `<em>${missing} points to go</em>`;
  return `<article><div class="card look-${prize.look}"><div class="face"><i class="pball"></i><strong>${data.me ? called(data.me) : "Your name"}</strong></div></div>
    <h3>${esc(prize.name)}</h3><span>${prize.mine ? "Yours" : `${prize.cost} points`}</span>${button}</article>`;
}

function render(root, data, on) {
  const v = data.values, has = data.balance !== null, first = { look: data.first, name: "Blue court", cost: 0, mine: true };
  const ways = [[v.open, "Open a game", "In Club, once a day.", "Club", "Open a game"], [v.join, "Take a seat in a game", "In a game that somebody else opened, once a day.", "Club", "Find a game"],
    [v.result, "Write the result", "After a game of the Club, for the player who writes it.", "Club", "See your games"]];
  root.innerHTML = `<div class="pb points">${data.problem ? `<p class="toast" role="alert">${esc(data.problem)}</p>` : ""}
  <section class="you">${menu("Points")}<div class="in youin"><div><h1>Play more,<br>win points</h1>
      <p>${has ? "Exchange them for a new look for your card. Only you can see your points." : "With an account, you win points for getting to know the site and for playing, and exchange them for a new look for your card."}</p>
      <div class="go">${has ? '<button class="next" data-page="Profile">See your card</button>' : '<button class="next" data-page="Welcome">Create an account</button>'}</div></div>
    <div class="purse"><b>${Math.max(0, data.balance)}</b>${data.balance === 1 ? "point" : "points"}${data.balance < 0 ? `<p>Your next ${-data.balance} points are for a game you left after using its points. Then you go up again.</p>` : ""}</div></div></section>
  <section class="ways"><div class="in" data-in><h2>How to win points.</h2>
    <p class="lead-in">Each tour shows you one page, and gives ${v.tour} points when you get to the end. See all ${Object.keys(TOURS).length} and you win ${v.all} more.</p>
    <div class="fives">${Object.entries(TOURS).map(([page, { goal, about }]) => `<button class="q" data-tour="${page}"><b>${goal}</b><span>${about}</span><em>${data.seen.includes(page) ? "Done" : `+${v.tour}`}</em></button>`).join("")}</div>
    <ul>${ways.map(([points, title, text, page, go]) => `<li><b>+${points}</b><div><strong>${title}</strong>${text}</div><button class="next" data-page="${page}">${go}</button></li>`).join("")}</ul>
    <p class="note">If you cancel a game or leave your seat, the points of that game go back.</p></div></section>
  <section class="prizes"><div class="in" data-in><h2>Choose a new card.</h2><p class="lead-in">It changes your card in Profile, and it is yours for good.</p>
    <div class="looks">${[first, ...data.prizes].map((prize) => lookCard(prize, data)).join("")}</div></div></section>
  ${data.rows.length ? `<section class="did"><div class="in"><h2>What you did.</h2><ol>${data.rows.map((row) => `<li><b>${row.points > 0 ? "+" : "−"}${Math.abs(row.points)}</b>${esc(row.text)}<span>${onDay(row.day)}</span></li>`).join("")}</ol></div></section>` : ""}${footer()}</div>`;
  root.querySelectorAll("[data-choose]").forEach((b) => b.onclick = () => on.act({ do: "choose", look: b.dataset.choose }));
  root.querySelectorAll("[data-wear]").forEach((b) => b.onclick = () => on.act({ do: "wear", look: b.dataset.wear }));
}
