import json
from typing import List, Optional

import streamlit as st
from dotenv import load_dotenv

from htn.models import HTNPlan, TaskUpdate
from htn.planner import HTNPlanner
from htn.utils import pretty_json


load_dotenv()

st.set_page_config(page_title="HTN Planner (Gemini)", layout="wide")

# Sidebar: settings
with st.sidebar:
    st.title("Settings")
    default_model = "gemini-2.5-flash"
    model_name = st.selectbox(
        "Gemini model",
        options=[
            "gemini-2.5-flash",
        ],
        index=0,
    )
    temperature = st.slider("Temperature", 0.0, 1.2, 0.4, 0.1)
    stream_output = st.checkbox("Stream model output", value=True)

st.title("HTN Planning Agent with Gemini")

# Initialize planner in session
if "planner" not in st.session_state:
    print("""Hierarchical Task Network (HTN) planning agent using Google Gemini models.""")
    st.session_state.planner = HTNPlanner(model_name=model_name, temperature=temperature)

# Allow updating planner config live
if st.session_state.planner.model_name != model_name or st.session_state.planner.temperature != temperature:
    st.session_state.planner = HTNPlanner(model_name=model_name, temperature=temperature)

planner: HTNPlanner = st.session_state.planner

# Input goal and context
col1, col2 = st.columns([3, 2])
with col1:
    goal = st.text_area(
        "Goal (natural language)",
        placeholder="Example: Plan a 1-day team offsite in San Francisco with budget under $2,000",
        height=140,
    )
    context = st.text_area(
        "Additional context (optional)",
        placeholder="Constraints, tools available, preferences, deadlines...",
        height=100,
    )
    if st.button("Plan with Gemini", type="primary", use_container_width=True):
        if not goal.strip():
            st.warning("Please enter a goal.")
        else:
            with st.spinner("Planning with Gemini..."):
                plan, raw = planner.plan(goal=goal, context=context or "", stream=stream_output)
                if plan is None:
                    st.error("Planning failed. See raw output for details.")
                else:
                    st.session_state["current_plan"] = plan
                st.session_state["raw_output"] = raw

with col2:
    st.subheader("Model Output (raw)")
    st.caption("Last raw response from the model (truncated if large)")
    st.code(st.session_state.get("raw_output", ""), language="json")

# Display plan
st.divider()
plan: Optional[HTNPlan] = st.session_state.get("current_plan")
if plan:
    st.subheader("Plan")

    with st.expander("Structured Plan JSON", expanded=False):
        st.code(pretty_json(plan.model_dump()), language="json")

    # Interactive task list with status
    for i, t in enumerate(plan.tasks):
        with st.container(border=True):
            cols = st.columns([6, 1, 1, 1])
            with cols[0]:
                st.markdown(f"**{i+1}. {t.title}**")
                if t.description:
                    st.caption(t.description)
                if t.dependencies:
                    st.caption(f"Depends on: {', '.join(map(str, t.dependencies))}")
                if t.subtasks:
                    st.markdown("Subtasks:")
                    for j, stask in enumerate(t.subtasks):
                        st.markdown(f"- {stask.title}")
            with cols[1]:
                st.selectbox(
                    "Status",
                    options=["pending", "in_progress", "done", "failed"],
                    index=["pending", "in_progress", "done", "failed"].index(t.status),
                    key=f"status_{i}",
                )
            with cols[2]:
                st.text_input("Owner", value=t.owner or "", key=f"owner_{i}")
            with cols[3]:
                st.text_input("ETA", value=t.eta or "", key=f"eta_{i}")

    # Apply updates and replan
    st.markdown("### Update & Replan")
    repl_context = st.text_area(
        "Replanning context (what changed?)",
        placeholder="E.g., venue not available on desired date, budget cut by $500, new constraint...",
        height=80,
    )
    repl_button_cols = st.columns([1, 1])
    with repl_button_cols[0]:
        if st.button("Apply Updates", use_container_width=True):
            # Gather updates from controls
            updates: List[TaskUpdate] = []
            for idx, t in enumerate(plan.tasks):
                new_status = st.session_state.get(f"status_{idx}", t.status)
                new_owner = st.session_state.get(f"owner_{idx}", t.owner)
                new_eta = st.session_state.get(f"eta_{idx}", t.eta)
                if new_status != t.status or new_owner != t.owner or new_eta != t.eta:
                    updates.append(TaskUpdate(index=idx, status=new_status, owner=new_owner, eta=new_eta))
            plan2 = planner.apply_updates(plan, updates)
            st.session_state["current_plan"] = plan2
            st.success("Updates applied.")
    with repl_button_cols[1]:
        if st.button("Replan with Gemini", type="primary", use_container_width=True):
            with st.spinner("Replanning with Gemini..."):
                plan, raw = planner.replan(
                    current_plan=st.session_state["current_plan"],
                    goal=goal or plan.goal,
                    context=(context or "") + ("\n" + repl_context if repl_context else ""),
                    stream=stream_output,
                )
                if plan is None:
                    st.error("Replanning failed. See raw output for details.")
                else:
                    st.session_state["current_plan"] = plan
                st.session_state["raw_output"] = raw

else:
    st.info("Enter a goal and click 'Plan with Gemini' to get started.")
