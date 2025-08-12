# streamlit_schedule_maker.py
import streamlit as st
import json
import pandas as pd
from datetime import datetime

# --------------------- Data models ---------------------
class Teacher:
    def __init__(self, name, notes=''):
        self.name = name
        self.notes = notes

    def to_dict(self):
        return {"name": self.name, "notes": self.notes}

    @staticmethod
    def from_dict(d):
        return Teacher(d['name'], d.get('notes',''))

class ClassGroup:
    def __init__(self, name):
        self.name = name

    def to_dict(self):
        return {"name": self.name}

    @staticmethod
    def from_dict(d):
        return ClassGroup(d['name'])

class Period:
    def __init__(self, label, start_time, end_time, is_break=False):
        self.label = label
        self.start_time = start_time
        self.end_time = end_time
        self.is_break = is_break

    def to_dict(self):
        return {"label": self.label, "start": self.start_time, "end": self.end_time, "is_break": self.is_break}

    @staticmethod
    def from_dict(d):
        return Period(d['label'], d['start'], d['end'], d.get('is_break', False))

class ScheduleProject:
    def __init__(self):
        self.teachers = []
        self.class_groups = []
        self.periods = []
        self.timetable = {}

    def to_dict(self):
        return {
            'teachers': [t.to_dict() for t in self.teachers],
            'class_groups': [c.to_dict() for c in self.class_groups],
            'periods': [p.to_dict() for p in self.periods],
            'timetable': self.timetable
        }

    @staticmethod
    def from_dict(d):
        p = ScheduleProject()
        p.teachers = [Teacher.from_dict(x) for x in d.get('teachers', [])]
        p.class_groups = [ClassGroup.from_dict(x) for x in d.get('class_groups', [])]
        p.periods = [Period.from_dict(x) for x in d.get('periods', [])]
        p.timetable = d.get('timetable', {})
        return p

# --------------------- Streamlit UI ---------------------
st.set_page_config(page_title="School Schedule Maker", layout="wide")

if "project" not in st.session_state:
    proj = ScheduleProject()
    proj.periods = [
        Period('P1', '08:00', '08:45'),
        Period('P2', '08:50', '09:35'),
        Period('P3', '09:50', '10:35'),
        Period('Break', '10:35', '10:50', is_break=True),
        Period('P4', '10:50', '11:35'),
        Period('P5', '11:40', '12:25'),
    ]
    st.session_state.project = proj

if "days" not in st.session_state:
    st.session_state.days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]

proj: ScheduleProject = st.session_state.project

st.title("📅 School Schedule Maker")

# ---- Sidebar management ----
st.sidebar.header("Manage Data")

with st.sidebar.expander("Days of Week"):
    new_day = st.text_input("Add Day", key="new_day")
    if st.button("Add Day"):
        if new_day.strip():
            st.session_state.days.append(new_day.strip())
            st.rerun()
    for i, day in enumerate(st.session_state.days):
        cols = st.columns([3,1])
        cols[0].write(day)
        if cols[1].button("❌", key=f"del_day_{i}"):
            st.session_state.days.pop(i)
            st.rerun()

with st.sidebar.expander("Teachers"):
    t_name = st.text_input("Add Teacher Name")
    t_notes = st.text_input("Notes")
    if st.button("Add Teacher"):
        if t_name:
            proj.teachers.append(Teacher(t_name.strip(), t_notes.strip()))
            st.rerun()
    for i, t in enumerate(proj.teachers):
        st.write(f"{t.name} ({t.notes})")
        if st.button(f"Remove Teacher {i}"):
            proj.teachers.pop(i)
            st.rerun()

with st.sidebar.expander("Class Groups"):
    c_name = st.text_input("Add Class Group")
    if st.button("Add Class"):
        if c_name:
            proj.class_groups.append(ClassGroup(c_name.strip()))
            st.rerun()
    for i, c in enumerate(proj.class_groups):
        st.write(c.name)
        if st.button(f"Remove Class {i}"):
            proj.class_groups.pop(i)
            st.rerun()

with st.sidebar.expander("Periods"):
    p_label = st.text_input("Label", key="p_label")
    p_start = st.text_input("Start (HH:MM)", key="p_start")
    p_end = st.text_input("End (HH:MM)", key="p_end")
    p_break = st.checkbox("Break", key="p_break")
    if st.button("Add Period"):
        try:
            datetime.strptime(p_start, "%H:%M")
            datetime.strptime(p_end, "%H:%M")
            proj.periods.append(Period(p_label.strip(), p_start, p_end, p_break))
            st.rerun()
        except ValueError:
            st.error("Invalid time format")
    for i, p in enumerate(proj.periods):
        st.write(f"{p.label} {p.start_time}-{p.end_time} {'[BREAK]' if p.is_break else ''}")
        if st.button(f"Remove Period {i}"):
            proj.periods.pop(i)
            st.rerun()

# ---- Schedule Grid ----
if proj.class_groups and proj.periods:
    st.subheader("Schedule Grid")
    for d_idx, day in enumerate(st.session_state.days):
        st.markdown(f"### {day}")
        for p_idx, p in enumerate(proj.periods):
            cols = st.columns(len(proj.class_groups) + 1)
            cols[0].write(f"**{p.label}**<br>{p.start_time}-{p.end_time}{'<br>BREAK' if p.is_break else ''}", unsafe_allow_html=True)
            for c_idx, cls in enumerate(proj.class_groups):
                key = f"{d_idx}|{p_idx}|{c_idx}"
                existing = proj.timetable.get(key, {})
                subj = cols[c_idx+1].text_input(f"{cls.name} Subject", value=existing.get('subject', ''), key=f"subj_{key}")
                teacher = cols[c_idx+1].selectbox(
                    "Teacher",
                    options=[""] + [t.name for t in proj.teachers],
                    index=([""] + [t.name for t in proj.teachers]).index(existing.get('teacher', '')) if existing.get('teacher', '') in [""] + [t.name for t in proj.teachers] else 0,
                    key=f"teach_{key}"
                )
                proj.timetable[key] = {"subject": subj, "teacher": teacher}

# ---- Save / Load / Export ----
st.subheader("Save / Load / Export")
save_json = json.dumps(proj.to_dict(), indent=2)
st.download_button("💾 Save JSON", save_json, file_name="schedule.json", mime="application/json")

uploaded = st.file_uploader("Load JSON Project", type="json")
if uploaded:
    proj = ScheduleProject.from_dict(json.load(uploaded))
    st.session_state.project = proj
    st.rerun()

if st.button("📤 Export CSV"):
    rows = []
    for d_idx, day in enumerate(st.session_state.days):
        for p_idx, p in enumerate(proj.periods):
            for c_idx, cls in enumerate(proj.class_groups):
                key = f"{d_idx}|{p_idx}|{c_idx}"
                entry = proj.timetable.get(key, {})
                rows.append([day, p.label, p.start_time, p.end_time, cls.name, entry.get('subject',''), entry.get('teacher','')])
    df = pd.DataFrame(rows, columns=["Day", "Period", "Start", "End", "Class", "Subject", "Teacher"])
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", csv, file_name="schedule.csv", mime="text/csv")
