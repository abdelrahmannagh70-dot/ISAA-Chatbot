import os
import time
import gradio as gr

import chatbot_engine

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
USER_AVATAR = os.path.join(ASSETS_DIR, 'user.svg')
ASSISTANT_AVATAR = os.path.join(ASSETS_DIR, 'assistant.svg')

WELCOME_MESSAGE = (
    "أهلاً بك في **ISAA Assistant** — المساعد الجامعي الذكي لطلاب الكلية 🎓\n\n"
    "تقدر تسألني بالعربي (أو بالعامية المصرية) أو بالإنجليزي عن:\n"
    "- 📅 **جداول المحاضرات والامتحانات**\n"
    "- 📊 **الدرجات والتظلمات وتسجيل المواد**\n"
    "- 💻 **الدخول على تطبيق الطالب ومنصات SIS و LMS**\n"
    "- 📚 **المواد الدراسية والدكاترة وأماكن القاعات والمكاتب**\n\n"
    "*Welcome! Ask me anything in Arabic or English about courses, campus locations, contacts, SIS, or LMS.*"
)

SUGGESTED_AR = [
    "إزاي أعرف جدول المحاضرات؟",
    "إزاي أشوف درجاتي؟",
    "إزاي أدخل على نظام LMS؟",
    "إزاي أغير كلمة المرور؟",
    "فين المحاضرات المسجلة؟",
]

SUGGESTED_EN = [
    "Where is the Student Affairs office?",
    "Who teaches DAI313?",
    "How do I register my courses?",
]

HEAD_HTML = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
"""

THEME = gr.themes.Soft(
    primary_hue=gr.themes.colors.blue,
    secondary_hue=gr.themes.colors.sky,
    neutral_hue=gr.themes.colors.slate,
    radius_size=gr.themes.sizes.radius_lg,
    font=[gr.themes.GoogleFont("Inter"), gr.themes.GoogleFont("Cairo"), "sans-serif"],
).set(
    body_background_fill="#F4F7FB",
    body_background_fill_dark="#0B1120",
    block_background_fill="#FFFFFF",
    block_background_fill_dark="#111827",
    block_border_color="#E2E8F0",
    block_border_color_dark="#1E293B",
    button_primary_background_fill="linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%)",
    button_primary_background_fill_hover="linear-gradient(135deg, #1E40AF 0%, #1D4ED8 100%)",
    button_primary_text_color="#FFFFFF",
)

CUSTOM_CSS = """
:root {
    --isaa-font: 'Inter', 'IBM Plex Sans Arabic', 'Cairo', system-ui, -apple-system, sans-serif;
    --isaa-primary: #1E3A8A;
    --isaa-accent: #0EA5E9;
    --isaa-surface: #FFFFFF;
    --isaa-border: #E2E8F0;
    --isaa-muted: #64748B;
}

* {
    font-family: var(--isaa-font) !important;
}

.gradio-container {
    max-width: 960px !important;
    margin: 0 auto !important;
    padding: 16px 18px 24px !important;
}

footer {
    display: none !important;
}

/* Header Bar */
#isaa-header {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 62%, #0284C7 100%);
    border-radius: 18px;
    padding: 18px 22px;
    color: #FFFFFF;
    box-shadow: 0 10px 28px rgba(15, 23, 42, 0.12);
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
}

.isaa-brand {
    display: flex;
    align-items: center;
    gap: 14px;
}

.isaa-logo-badge {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.25);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 24px;
    flex-shrink: 0;
    backdrop-filter: blur(8px);
}

.isaa-title {
    margin: 0;
    font-size: 1.32rem;
    font-weight: 700;
    letter-spacing: -0.01em;
    color: #FFFFFF;
    line-height: 1.25;
}

.isaa-subtitle {
    margin: 3px 0 0;
    font-size: 0.87rem;
    color: #DBEAFE;
    line-height: 1.4;
}

.isaa-status-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 13px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.22);
    font-size: 0.80rem;
    font-weight: 500;
    color: #F0F9FF;
    white-space: nowrap;
}

.isaa-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #34D399;
    box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.22);
}

/* Welcome Card & Suggested Chips */
#welcome-panel {
    background: var(--isaa-surface);
    border: 1px solid var(--isaa-border);
    border-radius: 16px;
    padding: 16px 18px;
    margin-bottom: 12px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    animation: isaaFadeUp 0.35s ease-out;
}

.welcome-hero-grid {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    flex-wrap: wrap;
    margin-bottom: 12px;
}

.welcome-hero-text h3 {
    margin: 0 0 4px;
    font-size: 1.03rem;
    font-weight: 700;
    color: #0F172A;
}

.welcome-hero-text p {
    margin: 0;
    font-size: 0.86rem;
    color: #475569;
}

.welcome-tags {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
}

.welcome-tag {
    font-size: 0.75rem;
    font-weight: 600;
    padding: 4px 10px;
    border-radius: 999px;
    background: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
}

.suggested-label {
    font-size: 0.82rem;
    font-weight: 600;
    color: #334155;
    margin: 6px 0 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
}

.suggested-grid {
    gap: 8px !important;
}

.suggested-chip {
    border-radius: 12px !important;
    border: 1px solid #CBD5E1 !important;
    background: #F8FAFC !important;
    color: #0F172A !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    padding: 9px 13px !important;
    min-height: 40px !important;
    transition: all 0.18s ease !important;
    text-align: center !important;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03) !important;
}

.suggested-chip:hover {
    border-color: #2563EB !important;
    background: #EFF6FF !important;
    color: #1E3A8A !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 10px rgba(37, 99, 235, 0.12) !important;
}

/* Chatbot Container & Bidirectional Bubbles */
#isaa-chatbot {
    border-radius: 18px !important;
    border: 1px solid var(--isaa-border) !important;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.05) !important;
    background: #FFFFFF !important;
}

#isaa-chatbot .message {
    animation: isaaFadeUp 0.24s ease-out;
    border-radius: 16px !important;
    line-height: 1.65 !important;
    font-size: 0.95rem !important;
}

/* Automatic per-paragraph RTL/LTR handling for Arabic, Egyptian Arabic, English, and mixed text */
#isaa-chatbot .message p,
#isaa-chatbot .message li,
#isaa-chatbot .message div,
#isaa-chatbot .prose,
#isaa-chatbot .md {
    unicode-bidi: plaintext !important;
    text-align: start !important;
}

#isaa-chatbot .message.user {
    background: linear-gradient(135deg, #1E3A8A 0%, #2563EB 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.18) !important;
}

#isaa-chatbot .message.user * {
    color: #FFFFFF !important;
}

#isaa-chatbot .message.bot {
    background: #F8FAFC !important;
    border: 1px solid #E2E8F0 !important;
    color: #0F172A !important;
}

/* Composer Row */
#composer-row {
    margin-top: 10px;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 16px;
    padding: 8px 10px;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05);
    align-items: flex-end !important;
    gap: 8px !important;
}

#composer-row:focus-within {
    border-color: #2563EB;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12);
}

#msg-input textarea {
    unicode-bidi: plaintext !important;
    text-align: start !important;
    font-size: 0.95rem !important;
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
    padding: 8px 6px !important;
}

#msg-input, #msg-input > label, #msg-input > div {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
}

#send-btn {
    border-radius: 12px !important;
    min-height: 44px !important;
    font-weight: 600 !important;
    padding: 0 20px !important;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.22) !important;
}

#clear-btn {
    border-radius: 12px !important;
    min-height: 44px !important;
    font-weight: 500 !important;
}

.isaa-footer-note {
    text-align: center;
    font-size: 0.78rem;
    color: var(--isaa-muted);
    margin-top: 10px;
    line-height: 1.5;
}

@keyframes isaaFadeUp {
    from {
        opacity: 0;
        transform: translateY(6px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

/* Dark mode adjustments */
.dark #welcome-panel,
.dark #isaa-chatbot,
.dark #composer-row {
    background: #111827 !important;
    border-color: #1E293B !important;
}

.dark .welcome-hero-text h3,
.dark .suggested-label {
    color: #F8FAFC !important;
}

.dark .welcome-hero-text p {
    color: #94A3B8 !important;
}

.dark .suggested-chip {
    background: #1E293B !important;
    border-color: #334155 !important;
    color: #F1F5F9 !important;
}

.dark .suggested-chip:hover {
    background: #1E3A8A !important;
    border-color: #3B82F6 !important;
}

.dark #isaa-chatbot .message.bot {
    background: #1E293B !important;
    border-color: #334155 !important;
    color: #F1F5F9 !important;
}

.dark #msg-input textarea {
    color: #F8FAFC !important;
}

/* Mobile & Tablet Responsiveness */
@media (max-width: 768px) {
    .gradio-container {
        padding: 10px 10px 16px !important;
    }
    #isaa-header {
        padding: 14px 16px;
        border-radius: 14px;
    }
    .isaa-title {
        font-size: 1.12rem;
    }
    .isaa-subtitle {
        font-size: 0.80rem;
    }
    #isaa-chatbot {
        height: 400px !important;
    }
}

@media (max-width: 480px) {
    #composer-row {
        flex-wrap: wrap !important;
    }
    #send-btn, #clear-btn {
        min-height: 40px !important;
        font-size: 0.85rem !important;
    }
}
"""


def initial_messages():
    return [{"role": "assistant", "content": WELCOME_MESSAGE}]


def respond(user_message, history):
    """Generator handler providing instant typing feedback and robust error handling."""
    text = (user_message or "").strip()
    history = list(history) if history else initial_messages()

    if not text:
        yield history, "", gr.update()
        return

    lang = chatbot_engine.detect_language(text)
    typing_text = (
        "⏳ *جاري البحث عن الإجابة...*"
        if lang == "ar"
        else "⏳ *Finding the best answer...*"
    )

    prior_history = list(history)
    updated = history + [
        {"role": "user", "content": text},
        {"role": "assistant", "content": typing_text},
    ]
    yield updated, "", gr.update(visible=False)

    # Brief pause makes the typing indicator visibly smooth before rendering the answer
    time.sleep(0.18)

    try:
        answer = chatbot_engine.get_response(text, prior_history)
    except Exception:
        answer = (
            "عذراً، حدث خطأ غير متوقع أثناء معالجة سؤالك. من فضلك جرب تاني أو امسح المحادثة وابدأ من جديد."
            if lang == "ar"
            else "Sorry, something went wrong while processing your question. Please try again or clear the chat."
        )

    updated[-1] = {"role": "assistant", "content": answer}
    yield updated, "", gr.update(visible=False)


def clear_conversation():
    """Reset the conversation back to the welcome screen and welcome message."""
    return initial_messages(), "", gr.update(visible=True)


def create_demo():
    """Build and return the Gradio Blocks application."""
    user_avatar = USER_AVATAR if os.path.exists(USER_AVATAR) else None
    bot_avatar = ASSISTANT_AVATAR if os.path.exists(ASSISTANT_AVATAR) else None

    with gr.Blocks(title="ISAA Assistant — LUM Student Assistant") as demo:
        gr.HTML(
            """
            <div id="isaa-header">
                <div class="isaa-brand">
                    <div class="isaa-logo-badge">🎓</div>
                    <div>
                        <h1 class="isaa-title">ISAA Assistant</h1>
                        <p class="isaa-subtitle">LUM Smart College Assistant • مساعد طلاب الجامعة الذكي</p>
                    </div>
                </div>
                <div class="isaa-status-pill">
                    <span class="isaa-dot"></span>
                    <span>Online • العربية &amp; English</span>
                </div>
            </div>
            """
        )

        with gr.Column(visible=True, elem_id="welcome-panel") as welcome_panel:
            gr.HTML(
                """
                <div class="welcome-hero-grid">
                    <div class="welcome-hero-text">
                        <h3>مرحباً بك في مساعد ISAA — اسأل بالعربي أو الإنجليزي</h3>
                        <p>إجابات سريعة وموثوقة عن الجداول، الدرجات، تطبيق الطالب، LMS/SIS، القاعات والدكاترة.</p>
                    </div>
                    <div class="welcome-tags">
                        <span class="welcome-tag">العربية / العامية</span>
                        <span class="welcome-tag">English</span>
                        <span class="welcome-tag">SIS &amp; LMS</span>
                    </div>
                </div>
                <div class="suggested-label">
                    <span>💡 أسئلة مقترحة للبدء:</span>
                    <span>Suggested questions</span>
                </div>
                """
            )
            with gr.Row(elem_classes=["suggested-grid"]):
                ar_buttons = [
                    gr.Button(q, elem_classes=["suggested-chip"], size="sm")
                    for q in SUGGESTED_AR
                ]
            with gr.Row(elem_classes=["suggested-grid"]):
                en_buttons = [
                    gr.Button(q, elem_classes=["suggested-chip"], size="sm")
                    for q in SUGGESTED_EN
                ]

        chatbot = gr.Chatbot(
            value=initial_messages(),
            layout="bubble",
            height=470,
            show_label=False,
            avatar_images=(user_avatar, bot_avatar),
            buttons=["copy", "copy_all"],
            elem_id="isaa-chatbot",
            autoscroll=True,
        )

        with gr.Row(elem_id="composer-row"):
            msg_input = gr.Textbox(
                placeholder="اكتب سؤالك هنا بالعربي أو الإنجليزي... (اضغط Enter للإرسال)",
                show_label=False,
                lines=1,
                max_lines=4,
                scale=8,
                autofocus=True,
                elem_id="msg-input",
            )
            send_btn = gr.Button(
                "إرسال / Send ➤",
                variant="primary",
                scale=2,
                elem_id="send-btn",
            )
            clear_btn = gr.Button(
                "مسح / Clear",
                variant="secondary",
                scale=1,
                elem_id="clear-btn",
            )

        gr.HTML(
            """
            <div class="isaa-footer-note">
                ISAA Assistant answers strictly from the verified LUM college knowledge base and does not access personal student records.
                <br>
                يجيب المساعد من قاعدة المعرفة الموثقة للكلية فقط ولا يملك صلاحية الوصول إلى حسابك الشخصي.
            </div>
            """
        )

        # Enter key & Send button
        msg_input.submit(
            fn=respond,
            inputs=[msg_input, chatbot],
            outputs=[chatbot, msg_input, welcome_panel],
        )
        send_btn.click(
            fn=respond,
            inputs=[msg_input, chatbot],
            outputs=[chatbot, msg_input, welcome_panel],
        )

        # Suggested question chips
        for btn, q_text in zip(ar_buttons + en_buttons, SUGGESTED_AR + SUGGESTED_EN):
            btn.click(
                fn=lambda hist, q=q_text: (yield from respond(q, hist)),
                inputs=[chatbot],
                outputs=[chatbot, msg_input, welcome_panel],
            )

        # Clear button
        clear_btn.click(
            fn=clear_conversation,
            inputs=[],
            outputs=[chatbot, msg_input, welcome_panel],
        )

    return demo


chat_app = create_demo()


if __name__ == '__main__':
    share_enabled = os.getenv('GRADIO_SHARE', 'false').lower() == 'true'
    server_port = int(os.getenv('GRADIO_SERVER_PORT', '7860'))
    chat_app.launch(
        theme=THEME,
        css=CUSTOM_CSS,
        head=HEAD_HTML,
        share=share_enabled,
        server_name='127.0.0.1',
        server_port=server_port,
        allowed_paths=[ASSETS_DIR],
    )
