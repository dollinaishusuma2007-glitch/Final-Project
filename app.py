import json
import os
from pathlib import Path

import requests
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv()

APP_DIR = Path(__file__).parent
NOTES_FILE = APP_DIR / "notes.json"
API_KEY = os.getenv("AI_API_KEY")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

st.set_page_config(page_title="Chatbot Study Notes", page_icon="📚", layout="wide")


def load_notes():
    if not NOTES_FILE.exists():
        return []
    try:
        with NOTES_FILE.open("r", encoding="utf-8") as notes_file:
            notes = json.load(notes_file)
        if not isinstance(notes, list):
            return []
        return [
            {
                "title": note.get("title", "Untitled note"),
                "body": note.get("body", ""),
                "subject": note.get("subject", "General"),
            }
            for note in notes
            if isinstance(note, dict)
        ]
    except (OSError, json.JSONDecodeError):
        return []


def save_notes(notes):
    with NOTES_FILE.open("w", encoding="utf-8") as notes_file:
        json.dump(notes, notes_file, indent=2, ensure_ascii=False)


def extract_uploaded_text(uploaded_file):
    if uploaded_file.name.lower().endswith(".pdf"):
        reader = PdfReader(uploaded_file)
        return "\n\n".join(page.extract_text() or "" for page in reader.pages).strip()
    return uploaded_file.getvalue().decode("utf-8", errors="replace").strip()


def selected_context(notes):
    if not notes:
        return "(No notes have been added for this subject.)"
    return "\n\n".join(f"### {note['title']}\n{note['body']}" for note in notes)


def ask_ai(instruction):
    if not API_KEY:
        raise RuntimeError("AI_API_KEY is missing from your .env file.")
    payload = {"contents": [{"parts": [{"text": instruction}]}]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
    response = requests.post(
        url,
        headers={"Content-Type": "application/json"},
        json=payload,
        timeout=45,
    )
    response.raise_for_status()
    return response.json()["candidates"][0]["content"]["parts"][0]["text"]


def add_message(role, content):
    st.session_state.messages.append({"role": role, "content": content})


if "notes" not in st.session_state:
    st.session_state.notes = load_notes()
if "messages" not in st.session_state:
    st.session_state.messages = []
if "active_subject" not in st.session_state:
    st.session_state.active_subject = "General"

with st.sidebar:
    st.header("📚 Study notes")
    st.caption("Choose a subject, then add or upload notes for your study chat.")
    subject = st.text_input("Current subject", key="active_subject", placeholder="e.g. Biology")
    subject = subject.strip() or "General"

    with st.form("new_note", clear_on_submit=True):
        note_title = st.text_input("Note title", placeholder="e.g. Cell structure")
        note_body = st.text_area("Write a note", height=120, placeholder="Paste your study material here...")
        add_note = st.form_submit_button("Save note", use_container_width=True)

    if add_note:
        if not note_body.strip():
            st.warning("Write a note before saving it.")
        else:
            st.session_state.notes.append({
                "title": note_title.strip() or "Untitled note",
                "body": note_body.strip(),
                "subject": subject,
            })
            save_notes(st.session_state.notes)
            st.rerun()

    uploaded_file = st.file_uploader("Upload subject notes", type=["pdf", "txt", "md", "csv", "json"])
    if uploaded_file is not None and st.button("Import uploaded notes", use_container_width=True):
        try:
            uploaded_text = extract_uploaded_text(uploaded_file)
            if not uploaded_text:
                st.warning("That file is empty or has no extractable text.")
            else:
                st.session_state.notes.append({
                    "title": Path(uploaded_file.name).stem.replace("_", " ").title(),
                    "body": uploaded_text,
                    "subject": subject,
                })
                save_notes(st.session_state.notes)
                st.rerun()
        except (OSError, ValueError) as error:
            st.error(f"Could not read that file: {error}")

    subject_notes = [note for note in st.session_state.notes if note["subject"] == subject]
    if subject_notes:
        st.divider()
        st.caption(f"{len(subject_notes)} note(s) in {subject}")
        for note_index, note in enumerate(subject_notes):
            with st.expander(note["title"]):
                st.write(note["body"])
                if st.button("Delete", key=f"delete_{subject}_{note_index}"):
                    st.session_state.notes.remove(note)
                    save_notes(st.session_state.notes)
                    st.rerun()
    else:
        st.info(f"No notes yet for {subject}.")

st.title(f"💬 {subject} chatbot")
st.write("Learn the basics, practise exam questions, or ask anything about your notes.")

metric_col1, metric_col2, metric_col3 = st.columns(3)
metric_col1.metric("Subject notes", len(subject_notes))
metric_col2.metric("Chat turns", len(st.session_state.messages) // 2)
metric_col3.metric("Study status", "Ready" if subject_notes else "Add notes")

if st.session_state.messages:
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

if not API_KEY:
    st.warning("Add `AI_API_KEY` to `.env` to enable AI answers. Notes and uploads still work without it.")

action_col, quiz_col, clear_col = st.columns([2, 2, 1])
with action_col:
    learn_basics = st.button("🧠 Learn basics", use_container_width=True)
with quiz_col:
    exam_questions = st.button("📝 Create exam questions", use_container_width=True)
with clear_col:
    if st.button("Clear chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

notes_context = selected_context(subject_notes)
history_context = "\n".join(
    f"{message['role'].title()}: {message['content']}"
    for message in st.session_state.messages[-8:]
)
action_prompt = None
if learn_basics:
    action_prompt = (
        f"Teach me the basics of {subject} using the study notes below. "
        "Give a beginner-friendly overview, define important terms, explain the main ideas, "
        "and finish with three quick checks for understanding.\n\n"
        f"Study notes:\n{notes_context}\n\nRecent conversation:\n{history_context or '(None)'}"
    )
elif exam_questions:
    action_prompt = (
        f"Create an exam practice set for {subject} using the study notes below. "
        "Include five questions with a mix of short answer and multiple choice, then provide "
        "an answer key with brief explanations.\n\n"
        f"Study notes:\n{notes_context}\n\nRecent conversation:\n{history_context or '(None)'}"
    )

prompt = st.chat_input(f"Ask a question about {subject}...")
if prompt:
    add_message("user", prompt)
    action_prompt = (
        f"Answer this question about {subject} using the study notes below when relevant. "
        "Explain the answer clearly and mention when the notes do not contain enough information.\n\n"
        f"Study notes:\n{notes_context}\n\nRecent conversation:\n{history_context or '(None)'}\n\nQuestion: {prompt}"
    )

if action_prompt:
    if prompt:
        with st.chat_message("user"):
            st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Studying your notes..."):
            try:
                answer = ask_ai(action_prompt)
                st.markdown(answer)
                add_message("assistant", answer)
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
                st.error(f"The AI request failed: {error}")

st.divider()
st.subheader("Smart study tools")
tool_chat, tool_recommend, tool_dashboard, tool_workflow = st.tabs(
    ["Study coach", "Next topic", "Progress dashboard", "Study workflow"]
)

with tool_chat:
    st.write("Use the chat above for explanations, follow-up questions, and exam practice grounded in your notes.")
    st.info("Tip: ask for a simpler explanation, an example, or a comparison between two ideas.")

with tool_recommend:
    st.write("Find the next topic to revise based on your interests and current notes.")
    preference = st.text_input("What do you want to learn next?", placeholder="e.g. chatbot memory and RAG")
    if st.button("Recommend a topic", key="recommend_topic"):
        recommendation_prompt = (
            f"I am studying {subject}. Based on these notes, recommend three next topics to learn. "
            "Rank them from most useful to least useful, explain why each fits, and suggest one practical exercise. "
            f"My preference is: {preference or 'I have no preference'}\n\nNotes:\n{notes_context}"
        )
        try:
            with st.spinner("Finding your next topic..."):
                st.markdown(ask_ai(recommendation_prompt))
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
            st.error(f"The recommendation failed: {error}")

with tool_dashboard:
    st.write("Upload a CSV of quiz results to see weak areas and generate a study insight.")
    progress_file = st.file_uploader("Upload quiz progress CSV", type=["csv"], key="progress_csv")
    if progress_file is not None:
        try:
            progress_data = pd.read_csv(progress_file)
            st.dataframe(progress_data, use_container_width=True)
            numeric_columns = progress_data.select_dtypes(include="number").columns.tolist()
            if numeric_columns:
                st.bar_chart(progress_data[numeric_columns])
                summary = progress_data[numeric_columns].describe().round(2).to_string()
                if st.button("Explain my progress", key="explain_progress"):
                    dashboard_prompt = (
                        f"Analyse this quiz progress for a student studying {subject}. "
                        "Identify strengths, weak areas, and three specific next study actions. Be encouraging but honest.\n\n"
                        f"Progress summary:\n{summary}"
                    )
                    try:
                        with st.spinner("Analysing progress..."):
                            st.markdown(ask_ai(dashboard_prompt))
                    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
                        st.error(f"The progress analysis failed: {error}")
            else:
                st.warning("The CSV needs at least one numeric score column.")
        except (OSError, ValueError) as error:
            st.error(f"Could not read the CSV: {error}")

with tool_workflow:
    st.write("Turn a study goal into a small plan. Review the plan before acting on it.")
    goal = st.text_area("Study goal", placeholder="e.g. Prepare for Friday's exam on intelligent applications")
    minutes = st.number_input("Available minutes", min_value=10, max_value=240, value=45, step=5)
    if st.button("Build study plan", key="build_study_plan"):
        if not goal.strip():
            st.warning("Enter a study goal first.")
        else:
            workflow_prompt = (
                f"Create a focused {minutes}-minute study plan for this goal: {goal}. "
                f"The subject is {subject}. Use the notes below when relevant. Include time blocks, active recall, "
                f"one practice task, and a final self-check.\n\nNotes:\n{notes_context}"
            )
            try:
                with st.spinner("Building your plan..."):
                    st.markdown(ask_ai(workflow_prompt))
            except (requests.RequestException, KeyError, IndexError, TypeError, ValueError, RuntimeError) as error:
                st.error(f"The study plan failed: {error}")