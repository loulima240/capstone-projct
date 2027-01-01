// The Privacy page, with what we save about a person, in simple words. It has to match what the code
// really does.

const KEPT = [
  ["If you create an account", "Your name, your email and which player you are. With a password, we keep only a code made from it, never the password, and we count wrong tries to stop guessing. With Google, we get your name and email from Google. We also keep the date when you accepted the terms of use, and which version. Your browser keeps a key that leaves you signed in for up to 30 days."],
  ["If you write in Club, or answer the first steps", "Your player's name, your side, the games you like, when you can play, what you say about yourself, the games you open or join, and your messages. Everyone who opens the site can see them, except the chat of a game, which only its players see. After a game, any of its four players can write the result, and it is saved for all four."],
  ["If you have friends in Club", "Who your friends are, the links you make to invite people, and the last time you used the site. Only your friends see if you are online, which means in the last two minutes. The link shows your name to who opens it, and works for about a week. You can remove a friend at any time."],
  ["If you win points", "What you did to win them (a tour, or a game in Club), the day, how many, the prizes you chose and the look of your card. The site shows them only to you, and never to other players."],
  ["If you save a result", "The names, the score, the date, the event and its kind (tournament, league or normal match). Everyone who opens the site can see them. Only the player of a result, signed in, or who saved it, in the same visit, can correct or delete it. A correction reaches the other players of the same match."],
  ["If you ask for the report of a match", "The numbers of that match and the names of its players are sent to the AI, which writes the report. We do not save it."],
  ["If you upload a photo or PDF", "It is sent to the AI to be read. We do not save the file, only the results that you choose to save."],
  ["If you talk to the coach", "Your messages are sent to the AI. With an account, we save your conversations, and the goals and game plans you ask for, so you can open them another day. Only you see them on the site, and you can delete each one in Coach. Without an account, we do not save the conversation, and your goals go when you close the page. We record the time, the size and the errors of each answer, without the text."],
  ["If you report a problem", "What you write, the page it is about and when you sent it. We do not save who you are. The site does not show it to anyone: only our team reads it."],
];
const OTHERS = [
  ["Anthropic", "https://www.anthropic.com/legal/privacy", "the AI that answers and reads photos. It deletes what it receives within 30 days, except where the law or its safety rules ask for longer"],
  ["MongoDB Atlas", "https://www.mongodb.com/legal/privacy/privacy-policy", "the database"],
  ["Streamlit Community Cloud", "https://streamlit.io/privacy", "runs the site, and may measure how it is used"],
  ["Langfuse", "https://langfuse.com/privacy", "the record of times and errors, without the text"],
  ["Google", "https://policies.google.com/privacy", "the letters of the site, and the sign-in if you choose it"],
  ["jsDelivr", "https://www.jsdelivr.com/terms/privacy-policy", "the 3D drawing library"],
];

function render(root, data) {
  const contact = data.contact ? `<a href="mailto:${esc(data.contact)}">${esc(data.contact)}</a>` : "";
  root.innerHTML = `<div class="pb privacy"><section class="lines intro">${menu("Privacy")}<div class="in"><h1>Your data,<br>in plain words</h1>
    <p>PadelBuddy is a student project by Afonso Lince and Lourenço Lima, at NOVA IMS. We decide what is kept here and why. We do not sell data, show ads or send emails.</p></div></section>
  <section class="more"><div class="in"><h2>What we keep.</h2><dl>${KEPT.map(([when, what]) => `<div><dt>${when}</dt><dd>${what}</dd></div>`).join("")}</dl>
    <p>You can look around without giving us any of this. We use it only to make the site do what you asked, and to find and fix errors. In the words of the law: to provide what you asked for, and our legitimate interest in keeping the site working.</p>
    <p><b>Other people's names.</b> Before you save a result with other people in it, make sure they do not mind. If your name is here and you do not want it, ask us to delete it. If you have an account as that player, you can correct or delete it yourself.</p></div></section>
  <section class="more"><div class="in"><h2>Who else handles it.</h2><ul>${OTHERS.map(([who, terms, what]) => `<li><a href="${terms}" target="_blank" rel="noopener">${who}</a>: ${what}.</li>`).join("")}</ul>
    <p>Some of these companies are in the United States, or may handle data there. The link on each name says how it protects the data it gets, also outside the European Union. Like any site you open, they can see your internet address.</p></div></section>
  <section class="more"><div class="in"><h2>For how long.</h2>
    <p>Until you delete it, or ask us to. When the project ends, on ${esc(data.until)} at the latest, we delete the accounts and everything that people wrote. We delete the records in Langfuse earlier, on ${esc(data.traces_until)}.</p></div></section>
  <section class="more"><div class="in"><h2>What you can do.</h2>
    <p>In Profile, you can delete your account, with your card, your games, your messages and your friends in Club, your points, your game plans and your conversations with the coach. Saved results stay: before you delete the account, delete those in Results, or ask the coach to. The goals of a player with recorded matches stay too: delete those in Coach.</p>
    <p>You can also ask us to see, correct, delete, limit the use of or send you what we have about you, or object to its use.${contact ? ` Write to ${contact}.` : ""}</p>
    <p>If you think we did something wrong, you can complain to the Portuguese data protection authority, <a href="https://www.cnpd.pt" target="_blank" rel="noopener">CNPD</a>.</p></div></section>${footer()}</div>`;
}
