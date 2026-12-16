"""
    pip install streamlit requests
    streamlit run frontend/src/app.py
"""
import time

import requests
import streamlit as st

API_URL = "http://localhost:8000/chat"  # endpoint nhận câu hỏi (POST)

SUGGESTIONS = [
    "Làm sao để đăng ký học phần?",
    "Học phí mỗi kỳ là bao nhiêu?",
    "Thư viện mở cửa lúc mấy giờ?",
    "Điều kiện để xét học bổng?",
]

st.set_page_config(page_title="VGU Assistant", page_icon="🎓", layout="centered")

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] { background-color: #082f5f; }
    [data-testid="stSidebar"] * { color: #ffffff; }
    [data-testid="stSidebar"] .stButton button {
        text-align: left; width: 100%;
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.18);
        border-radius: 10px;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background: rgba(255,255,255,0.2);
        border-color: #f2b705;
    }
    .block-container { padding-top: 2rem; max-width: 760px; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ===== Các hàm xử lý =====
def ask_backend(question):
    """Send Q to backend and get the ans"""
    response = requests.post(API_URL, json={"message": question}, timeout=130)
    response.raise_for_status()
    data = response.json()
    # Backend field name
    return data.get("answer") or data.get("response") or data.get("reply") or str(data)

def pick_suggestion(question):
    st.session_state.pending = question

def new_chat():
    st.session_state.messages = []
    st.session_state.pending = None

# ===== Chat Session History =====
st.session_state.setdefault("messages", [])
st.session_state.setdefault("pending", None)

with st.sidebar:
    st.title("🎓 VGU Assistant")
    st.caption("Trợ lý dành cho sinh viên VGU")
    st.button("Cuộc trò chuyện mới", on_click=new_chat, use_container_width=True)
    st.divider()
    st.caption("Câu trả lời có thể chưa chính xác, hãy kiểm tra lại với phòng đào tạo.")

# ===== Chat Session =====
if not st.session_state.messages and not question:
    st.title("Xin chào, mình là VGU Assistant")
    st.write("Bạn có thể hỏi về đăng ký học phần, học phí, học bổng, thư viện và các thủ tục khác của trường.")
    columns = st.columns(2)
    for i, suggestion in enumerate(SUGGESTIONS):
        columns[i % 2].button(suggestion, on_click=pick_suggestion, args=(suggestion,))

# Show back old chat
for msg in st.session_state.messages:
    avatar = "🎓" if msg["role"] == "assistant" else None
    with st.chat_message(msg["role"], avatar=avatar):
        st.write(msg["content"])

if question:
    # Show user's Q
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.write(question)

    # Call bot and show ans
    with st.chat_message("assistant", avatar="🎓"):
        with st.spinner("Đang suy nghĩ..."):
            try:
                answer = ask_backend(question)
            except (requests.RequestException, ValueError) as error:
                answer = f"Không gọi được backend ({error}). Hãy kiểm tra server đã chạy chưa rồi gửi lại câu hỏi."
        st.write(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
