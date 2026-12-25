
import streamlit as st

from src.data_chatbot import ask_data


def render_chatbot_dashboard():

    st.header("Ask Your Data")

    st.caption(
        "AI-powered business analytics using Gemini, "
        "DuckDB and natural-language-to-SQL."
    )

    st.info(
        "Ask questions about orders, revenue, profitability, "
        "delivery performance and aggregated business metrics."
    )

    try:
        api_key = st.secrets["GEMINI_API_KEY"]

    except (KeyError, FileNotFoundError):
        st.warning(
            "Gemini API key is not configured. "
            "Please configure Streamlit Secrets."
        )
        return

    if not api_key:
        st.warning("Gemini API key is empty.")
        return

    if "zippto_chat_history" not in st.session_state:
        st.session_state.zippto_chat_history = []

    st.subheader("Suggested Questions")

    questions = [
        "Which city has the worst night contribution margin per order since launch?",
        "Compare day and night average order value since launch.",
        "What is the total net GMV by city since launch?",
        "What percentage of night orders are delivered on time?",
        "How many night orders were placed in each week?",
        "Compare night contribution margin between free delivery and control groups."
    ]

    selected_question = st.selectbox(
        "Choose a sample question",
        ["Select a question"] + questions,
        key="zippto_sample_question"
    )

    col1, col2 = st.columns(2)

    with col1:
        ask_sample = st.button(
            "Ask Selected Question",
            width="stretch",
            disabled=selected_question == "Select a question"
        )

    with col2:
        if st.button(
            "Clear Chat",
            width="stretch"
        ):
            st.session_state.zippto_chat_history = []
            st.rerun()

    st.divider()

    for message in st.session_state.zippto_chat_history:

        with st.chat_message("user"):
            st.write(message["question"])

        with st.chat_message("assistant"):

            st.markdown(message["answer"])

            with st.expander("View Generated SQL"):
                st.code(
                    message["sql"],
                    language="sql"
                )

            with st.expander("View Query Results"):
                st.dataframe(
                    message["result"],
                    width="stretch",
                    hide_index=True
                )

    user_question = st.chat_input(
        "Ask a business question about Zippto...",
        key="zippto_chat_input"
    )

    question = None

    if ask_sample:
        question = selected_question

    elif user_question:
        question = user_question

    if question:

        if len(question) > 1000:
            st.warning(
                "Please keep questions under 1000 characters."
            )
            return

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "Generating SQL and analysing your data..."
            ):

                try:
                    response = ask_data(
                        question,
                        api_key
                    )

                    st.markdown(response["answer"])

                    with st.expander("View Generated SQL"):
                        st.code(
                            response["sql"],
                            language="sql"
                        )

                    with st.expander("View Query Results"):
                        st.dataframe(
                            response["result"],
                            width="stretch",
                            hide_index=True
                        )

                    st.session_state.zippto_chat_history.append(
                        response
                    )

                except Exception:
                    st.error(
                        "Unable to answer this question. "
                        "Try rephrasing it or check the "
                        "API configuration."
                    )

    st.divider()

    st.caption(
        "Powered by Google Gemini and DuckDB. "
        "Queries are restricted to approved read-only "
        "SQL operations. AI-generated answers should "
        "be verified using the displayed SQL and query results."
    )

    st.caption(
        "The chatbot analyses aggregated business data "
        "independently of dashboard sidebar filters. "
        "Individual transactions, unique customer counts, "
        "repeat purchases and assigned-user conversion "
        "are not available through the chatbot. "
        "Customer metrics remain available in the analytical reports."
    )
