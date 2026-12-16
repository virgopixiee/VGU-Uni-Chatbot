const copy = {
  vi: {
    heading: "Bạn muốn biết gì về CSE?", description: "Tìm hiểu ngành Khoa học máy tính tại VGU, từ điều kiện xét tuyển đến các môn học.",
    topics: ["Ngành CSE thì học gì?", "Điều kiện đầu vào ngành CSE?", "Học phí ngành CSE?", "Học CSE ra làm gì?"],
    label: "Câu hỏi của bạn", placeholder: "Nhập câu hỏi về CSE…", send: "Gửi", you: "Bạn", loading: "Đang tìm câu trả lời…",
    error: "Chưa kết nối được với trợ lý.", missing: "Dữ liệu đang chờ được lập chỉ mục.", retry: "Thử lại", source: "Nguồn"
  },
  en: {
    heading: "What would you like to know about CSE?", description: "Explore Computer Science at VGU, from entry requirements to the courses you’ll study.",
    topics: ["What will I study in CSE?", "What are the CSE entry requirements?", "How much is CSE tuition?", "What careers can CSE graduates pursue?"],
    label: "Your question", placeholder: "Ask about the CSE program…", send: "Send", you: "You", loading: "Looking up your question…",
    error: "Couldn’t reach the assistant.", missing: "The knowledge index is awaiting setup.", retry: "Try again", source: "Source"
  }
};
const byId = id => document.getElementById(id);
const input = byId("question");
const form = document.querySelector("form");
let lang = "vi";
let pending = false;

function selectLanguage(value) {
  lang = value;
  document.documentElement.lang = value;
  const t = copy[value];
  for (const id of ["heading", "description", "label"]) byId(id).textContent = t[id];
  input.placeholder = t.placeholder;
  byId("send-label").textContent = t.send;
  for (const code of Object.keys(copy)) byId(code).setAttribute("aria-pressed", String(value === code));
  byId("topics").replaceChildren(...t.topics.map(title => {
    const button = document.createElement("button");
    button.textContent = title;
    button.onclick = () => submit(title);
    return button;
  }));
}
function message(kind, author, text) {
  const article = document.createElement("article");
  article.className = kind;
  const label = document.createElement("b");
  label.textContent = author;
  const body = document.createElement("p");
  body.textContent = text;
  article.append(label, body);
  byId("conversation").append(article);
  return article;
}
async function submit(question, retry = false) {
  question = question.trim();
  if (pending || question.length < 2) return;
  pending = true;
  const t = copy[lang];
  document.body.classList.add("started");
  if (!retry) { message("ask", t.you, question); input.value = ""; }
  byId("send").disabled = true;
  byId("status").textContent = t.loading;
  let errorText = t.error;
  try {
    const response = await fetch("/chat", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({message: question})});
    if (response.status === 409) errorText = t.missing;
    if (!response.ok) throw new Error();
    const data = await response.json();
    const suggestions = data.suggestions || [];
    const answer = suggestions.length ? data.answer.split("\n\n")[0] : data.answer;
    const article = message("reply", "VGU Assistant", answer);
    for (const title of suggestions) {
      const choice = document.createElement("button");
      choice.className = "choice";
      choice.textContent = title;
      choice.onclick = () => submit(title);
      article.append(choice);
    }
    data.sources.forEach((source, index) => {
      if (!/^https?:\/\//i.test(source.url)) return;
      const link = document.createElement("a");
      link.href = source.url;
      link.textContent = t.source + " " + (index + 1) + " · " + source.title;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      article.append(link);
    });
  } catch {
    const article = message("reply", "VGU Assistant", errorText);
    const button = document.createElement("button");
    button.className = "retry";
    button.textContent = t.retry;
    button.onclick = () => { if (!pending) { article.remove(); submit(question, true); } };
    article.append(button);
  } finally {
    pending = false;
    byId("send").disabled = false;
    byId("status").textContent = "";
    form.scrollIntoView({block: "nearest"});
  }
}
for (const value of Object.keys(copy)) byId(value).onclick = () => selectLanguage(value);
form.onsubmit = event => { event.preventDefault(); submit(input.value); };
input.onkeydown = event => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    form.requestSubmit();
  }
};
input.minLength = 2;
selectLanguage(lang);
