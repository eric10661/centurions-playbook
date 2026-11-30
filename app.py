import json
from pathlib import Path
import streamlit as st

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="NVHAA Centurions Playbook",
    page_icon="🏀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- MOBILE-FRIENDLY STYLING ---
st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2.5rem;
            max-width: 900px;
        }
        h1, h2, h3 {
            letter-spacing: -0.02em;
        }
        .stButton > button {
            width: 100%;
            border-radius: 8px;
            font-weight: 600;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- TEAM PASSWORD GATE ---
def check_password() -> bool:
    """Restricts access to players and staff using a team passcode."""
    if st.session_state.get("authenticated", False):
        return True

    team_passcode = st.secrets.get("TEAM_PASSCODE", "Centurions2026")

    st.title("🏀 NVHAA Centurions Playbook")
    st.caption("Authorized players and coaching staff only.")

    with st.form("login_form"):
        entered_code = st.text_input("Enter Team Passcode", type="password")
        submitted = st.form_submit_button("Unlock Playbook")

        if submitted:
            if entered_code == team_passcode:
                st.session_state["authenticated"] = True
                st.rerun()
            else:
                st.error("Incorrect passcode. Check with Coach for the team code.")
    return False


if not check_password():
    st.stop()


# --- PLAYBOOK DATA LOADER ---
PLAYBOOK_DIR = Path("playbook")
CATEGORIES = ["Core Principles", "Man", "Zone", "BLOB", "SLOB", "Defense"]
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def format_title(stem: str) -> str:
    """Converts '01_Zoom_Action' into '01 Zoom Action'."""
    return stem.replace("_", " ").replace("-", " ").strip()


def get_plays_in_category(category: str) -> dict[str, dict]:
    """Scans a category folder and groups matching PDF/image, notes, and video files by stem."""
    folder = PLAYBOOK_DIR / category
    if not folder.exists():
        return {}

    plays: dict[str, dict] = {}
    for file_path in sorted(folder.iterdir()):
        if file_path.name.startswith(".") or file_path.is_dir():
            continue

        # Handle accidental Windows '.json.txt' double extensions cleanly
        if file_path.name.lower().endswith(".json.txt"):
            stem = file_path.name[:-9]
            ext = ".json"
        else:
            stem = file_path.stem
            ext = file_path.suffix.lower()

        if stem not in plays:
            plays[stem] = {
                "title": format_title(stem),
                "pdf": None,
                "image": None,
                "notes": None,
                "video": None,
                "error": None,
            }

        if ext == ".pdf":
            plays[stem]["pdf"] = file_path
        elif ext in IMAGE_EXTS:
            plays[stem]["image"] = file_path
        elif ext in {".md", ".txt"}:
            plays[stem]["notes"] = file_path.read_text(encoding="utf-8")
        elif ext == ".mp4":
            plays[stem]["video"] = str(file_path)
        elif ext == ".json":
            try:
                raw_text = file_path.read_text(encoding="utf-8").strip()
                data = json.loads(raw_text)
                if data.get("video_url"):
                    plays[stem]["video"] = data["video_url"]
                else:
                    plays[stem]["error"] = f"`{file_path.name}` is missing the `\"video_url\"` key."
            except json.JSONDecodeError as exc:
                plays[stem]["error"] = f"Formatting typo in `{file_path.name}`: {exc}"

    return plays


# --- SIDEBAR NAVIGATION ---
with st.sidebar:
    st.header("🏀 Centurions Playbook")

    selected_category = st.radio(
        "Playbook Section",
        CATEGORIES,
        index=0,
    )

    st.divider()

    plays = get_plays_in_category(selected_category)

    if plays:
        search_query = st.text_input("Filter plays", placeholder="Type play name...")
        filtered_stems = [
            stem
            for stem, data in plays.items()
            if search_query.lower() in data["title"].lower()
        ]

        if filtered_stems:
            selected_stem = st.selectbox(
                "Select Play / Principle",
                options=filtered_stems,
                format_func=lambda s: plays[s]["title"],
            )
        else:
            st.warning("No matching plays found.")
            selected_stem = None
    else:
        selected_stem = None

    st.divider()
    if st.button("Lock App"):
        st.session_state["authenticated"] = False
        st.rerun()


# --- MAIN DISPLAY AREA ---
st.subheader(selected_category)

if not PLAYBOOK_DIR.exists():
    st.info(
        "Create a `playbook/` folder in your repository with subfolders: "
        "`Core Principles`, `Man`, `Zone`, `BLOB`, `SLOB`, and `Defense`."
    )
    st.stop()

if not plays:
    st.info(f"No plays uploaded to `{selected_category}` yet.")
    st.stop()

if selected_stem:
    play = plays[selected_stem]
    st.title(play["title"])

    if play["error"]:
        st.error(play["error"])

    # 1. Play Diagram or PDF
    if play["image"]:
        st.image(str(play["image"]), use_container_width=True)
    elif play["pdf"]:
        st.pdf(str(play["pdf"]), height=650)

    # 2. Coaching Points / Rules
    if play["notes"]:
        st.markdown("### Coaching Points & Rules")
        st.markdown(play["notes"])

    # 3. Embedded Game / Practice Film
    if play["video"]:
        st.markdown("### Game / Practice Film")
        st.video(play["video"])

    if not any([play["image"], play["pdf"], play["notes"], play["video"], play["error"]]):
        st.warning("This entry has no diagram, PDF, notes, or video attached yet.")
