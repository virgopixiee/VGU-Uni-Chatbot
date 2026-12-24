"""
pip install streamlit requests
streamlit run frontend/src/app.py
"""

import requests
import streamlit as st

API_URL = "http://localhost:8000/chat"

SUGGESTIONS = [
    "📚 Hướng dẫn đăng ký học phần",
    "💳 Tra cứu học phí",
    "📖 Thông tin thư viện",
    "🏅 Điều kiện xét học bổng",
]

AVATARS = {"user": "🧑‍🎓", "assistant": "🎓"}

st.set_page_config(page_title="VGU Assistant", page_icon="🎓", layout="centered")

NAVY = "#0b2a4a"
ORANGE = "#f28c18"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700&display=swap');

/* Không dùng selector * để tránh làm hỏng font icon của Streamlit */
.stApp, .stApp p, .stApp li, .stApp h1, .stApp h2, .stApp h3,
.stApp button, .stApp textarea { font-family:'Be Vietnam Pro',sans-serif; }

.stApp { background:#f8fafc; }
[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:820px; padding-top:3.5rem; }

.hero { background:NAVY; border-radius:20px; padding:2rem; margin-bottom:1rem; }
.hero .school { color:#ffc56d; font-weight:600; margin-bottom:.5rem; }
.hero .title { color:#fff; font-size:clamp(1.6rem,4vw,2.3rem); font-weight:700; line-height:1.25; }
.hero .sub { color:#dbe8f5; line-height:1.7; margin-top:.6rem; }
.hero.compact { padding:1rem 1.4rem; }
.hero.compact .title { font-size:1.2rem; }

[data-testid="stSidebar"] { background:NAVY; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] p { color:#fff; }
[data-testid="stSidebar"] .stButton button {
    background:ORANGE; border:none; border-radius:12px; font-weight:600;
}
[data-testid="stSidebar"] .stButton button p { color:NAVY; }

[data-testid="stMain"] .stButton button {
    min-height:72px; background:#fff; color:NAVY;
    border:1px solid #dbe3ec; border-radius:14px;
}
[data-testid="stMain"] .stButton button:hover { border-color:ORANGE; background:#fff8ee; }

[data-testid="stChatMessage"] {
    background:#fff; border:1px solid #e3e9f0; border-radius:16px; padding:.9rem 1.1rem;
}
/* Phân biệt tin nhắn theo key của container, không phụ thuộc loại avatar */
[class*="st-key-user-"] [data-testid="stChatMessage"] {
    background:#ebf4ff; border-color:#d3e6fb;
}
</style>
""".replace("NAVY", NAVY).replace("ORANGE", ORANGE)

# HTML không thụt lề, không có dòng trống: nếu có, Markdown sẽ in ra thành code
HERO_FULL = (
    '<div class="hero">'
    '<div class="school">🎓 Vietnamese-German University</div>'
    '<div class="title">Xin chào, mình là VGU Assistant</div>'
    '<div class="sub">Hỏi mình về học phần, học phí, học bổng, thư viện, '
    'lịch học và các thủ tục học vụ.</div>'
    '</div>'
)
HERO_COMPACT = '<div class="hero compact"><div class="title">🎓 VGU Assistant</div></div>'


def recent_history(chat_messages):
    # everything before the new question: the first message and the last 5
    # (the first one is kept so "what was my first question?" still works)
    earlier = chat_messages[:-1]
    return earlier if len(earlier) <= 6 else earlier[:1] + earlier[-5:]


def ask_backend(question, history=None):
    payload = {"message": question, "history": history or []}
    response = requests.post(API_URL, json=payload, timeout=130)
    response.raise_for_status()
    data = response.json()
    return (
        data.get("answer")
        or data.get("response")
        or data.get("reply")
        or str(data)
    )


def pick_suggestion(question):
    st.session_state.pending = question


def new_chat():
    st.session_state.messages = []
    st.session_state.pending = None


def show_message(index, role, content):
    with st.container(key=f"{role}-{index}"):
        with st.chat_message(role, avatar=AVATARS[role]):
            st.markdown(content)


st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending", None)

st.markdown(CSS, unsafe_allow_html=True)

with st.sidebar:
    st.title("🎓 VGU")
    st.markdown("Cổng hỗ trợ sinh viên")
    st.button("✨ Cuộc trò chuyện mới", on_click=new_chat, use_container_width=True)
    st.divider()
    st.markdown(
        "Thông tin chỉ mang tính tham khảo. "
        "Vui lòng xác nhận với phòng đào tạo khi cần."
    )

typed_question = st.chat_input("Hãy đặt câu hỏi về VGU...")
question = st.session_state.pending or typed_question
st.session_state.pending = None

started = bool(st.session_state.messages or question)
st.markdown(HERO_COMPACT if started else HERO_FULL, unsafe_allow_html=True)

if not started:
    columns = st.columns(2)
    for i, suggestion in enumerate(SUGGESTIONS):
        columns[i % 2].button(
            suggestion,
            key=f"suggestion-{i}",
            on_click=pick_suggestion,
            args=(suggestion,),
            use_container_width=True,
        )

for i, msg in enumerate(st.session_state.messages):
    show_message(i, msg["role"], msg["content"])

if question:
    index = len(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": question})
    show_message(index, "user", question)

    with st.container(key=f"assistant-{index + 1}"):
        with st.chat_message("assistant", avatar=AVATARS["assistant"]):
            with st.spinner("VGU Assistant đang tìm câu trả lời..."):
                try:
                    answer = ask_backend(question, recent_history(st.session_state.messages))
                except (requests.RequestException, ValueError) as error:
                    answer = (
                        f"Không gọi được backend ({error}). "
                        "Hãy kiểm tra server rồi thử lại."
                    )
            st.markdown(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
