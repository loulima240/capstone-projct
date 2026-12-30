// The Terms page, with what a person accepts to have an account, in simple words. If this text changes, TERMS in
// accounts.py has to change too.

const TERMS = [
  ["What this is", "A student project, made to learn and to be evaluated. It is free, and it is not a commercial service. It can have errors, change or stop at any time."],
  ["The coach and the numbers", "The coach is an AI. It can be wrong, and so can the numbers. Its advice does not replace a real coach, a doctor or a physiotherapist. You decide what you do on court, and if something hurts, stop."],
  ["Your account", "Create it for yourself, with an email that is yours. Only say that you are a recorded player if you are that person. Keep your password safe."],
  ["What you write and upload", "You are responsible for it. Only upload a photo or a PDF if you may share it and the names on it. Do not insult anyone, do not pretend to be someone else, and do not write private things about other people."],
  ["Games with other people", "Club helps you find people to play with. We do not check who they are, and we do not book courts or take part in what you arrange."],
  ["If someone does not follow this", "We can delete what they wrote, and their account."],
];

function render(root, data) {
  const contact = `<a href="mailto:${esc(data.contact)}">${esc(data.contact)}</a>`;
  root.innerHTML = `<div class="pb privacy"><section class="lines intro">${menu("Terms")}<div class="in"><h1>Terms of use,<br>in plain words</h1>
    <p>PadelBuddy is a student project by Afonso Lince and Lourenço Lima, at NOVA IMS. You accept these terms when you create an account. Version of ${esc(data.version)}.</p></div></section>
  <section class="more"><div class="in"><h2>What you accept.</h2><dl>${TERMS.map(([what, text]) => `<div><dt>${what}</dt><dd>${text}</dd></div>`).join("")}</dl></div></section>
  <section class="more"><div class="in"><h2>Your data.</h2>
    <p>The <button class="plainb" data-page="Privacy">Privacy</button> page says what we keep about you, why, and how to have it deleted. With your account we also keep the date when you accepted these terms, and their version.</p></div></section>
  <section class="more"><div class="in"><h2>If you change your mind.</h2>
    <p>You can delete your account in Profile at any time. The project ends on ${esc(data.until)} at the latest, and the accounts are deleted then. If these terms change, we ask you again before you go on using your account.</p>
    <p>Nothing here takes away the rights that the law gives you. Questions? Write to ${contact}.</p></div></section>${footer()}</div>`;
}
