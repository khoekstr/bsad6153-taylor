"""Private article workspace; all persistence uses the authenticated owner role."""
import json
import streamlit as st
if __package__:
    from . import library_access as access
else:
    import library_access as access


def edit_note(row):
    with st.expander('Edit, history and recovery'):
        with st.form(f"edit_{row['note_id']}"):
            note=st.text_area('Note',value=row['notes'] or '')
            quote=st.text_area('Quote',value=row['quoted_passage'] or '')
            location=st.text_input('Reference',value=row['key_references'] or '')
            save=st.form_submit_button('Save edited note')
            delete=st.form_submit_button('Move to trash')
            if save or delete:
                access.revise_note(row['note_id'],row['last_updated_at'],note,quote,location,delete)
                st.rerun()
        for i,revision in enumerate(access.note_history(row['note_id'])):
            old=revision['snapshot']
            st.caption(str(revision['changed_at']))
            st.text(old.get('notes') or old.get('quoted_passage') or 'Progress entry')
            if st.button('Restore this version',key=f"restore_{row['note_id']}_{i}"):
                access.revise_note(row['note_id'],row['last_updated_at'],old.get('notes') or '',
                                   old.get('quoted_passage') or '',old.get('key_references') or '')
                st.rerun()


def show_note(row):
    with st.container(border=True):
        st.caption(row["noted_at"].strftime("%b %d, %Y"))
        if row["notes"]:
            st.text(row["notes"])
        if row["quoted_passage"]:
            st.markdown("**Saved quote**")
            st.text(row["quoted_passage"])
        if row["key_references"]:
            st.caption(row["key_references"])
        if row.get("value_rating") is not None:
            st.caption(f"My interest rating · {row['value_rating']}/5")
        if row.get("value_reason"):
            st.text(row["value_reason"])
        if row["reading_status"]:
            st.caption(access.PROGRESS[row["reading_status"]])
        if row.get("stopped_reason"):
            st.text(row["stopped_reason"])
        if row["deleted_at"]:
            if st.button("Restore note", key=f"undelete_{row['note_id']}"):
                access.revise_note(row["note_id"], row["last_updated_at"], row["notes"] or "",
                                   row["quoted_passage"] or "", row["key_references"] or "")
                st.rerun()
        else:
            edit_note(row)


def notebook_tools(notes, assessments, note_form):
    with st.expander("Notebook tools"):
        st.download_button(
            "Export my notes and reading details",
            json.dumps({"notes": notes, "assessments": assessments}, default=str, ensure_ascii=False, indent=2),
            file_name="research-library.json", mime="application/json",
        )
        tool = st.selectbox("Manage notes", ["Choose an option", "General notes", "Deleted notes"])
        if tool == "General notes":
            if st.session_state.pop("notebook_saved", False):
                st.success("Note saved.")
            note_form(None)
            for row in notes:
                if row["work_id"] is None and not row["deleted_at"]:
                    show_note(row)
        elif tool == "Deleted notes":
            st.caption("Restore a note here if you deleted it by mistake.")
            for row in notes:
                if row["deleted_at"]:
                    show_note(row)
