import streamlit as st
import pandas as pd
from datetime import datetime
import os

def render(chat_log_path):
    """Render chat interface with message history and persistence"""

    st.subheader("💬 Project Chat & Notes")

    # Initialize chat log file if it doesn't exist
    if not os.path.exists(chat_log_path):
        initial_df = pd.DataFrame(columns=['Timestamp', 'User', 'Message', 'Context', 'Session_ID'])
        initial_df.to_csv(chat_log_path, index=False)

    # Load chat history
    try:
        chat_history = pd.read_csv(chat_log_path)
    except Exception as e:
        st.error(f"Error loading chat history: {str(e)}")
        chat_history = pd.DataFrame(columns=['Timestamp', 'User', 'Message', 'Context', 'Session_ID'])

    # Context selector
    col1, col2 = st.columns([2, 1])

    with col1:
        context_type = st.selectbox(
            "Chat Context",
            ["General", "Task", "Issue", "Session"],
            help="Select the context for your messages"
        )

    with col2:
        if context_type != "General":
            context_id = st.text_input(f"{context_type} ID", "")
        else:
            context_id = ""

    # Filter messages by context
    if len(chat_history) > 0:
        if context_type == "General":
            filtered_messages = chat_history[
                (chat_history['Context'] == 'General') | (chat_history['Context'].isna())
            ]
        else:
            filtered_messages = chat_history[
                (chat_history['Context'] == context_type) &
                (chat_history['Session_ID'].astype(str) == str(context_id))
            ]
    else:
        filtered_messages = pd.DataFrame(columns=['Timestamp', 'User', 'Message', 'Context', 'Session_ID'])

    # Display chat history
    st.markdown("---")
    st.subheader("📜 Message History")

    if len(filtered_messages) > 0:
        # Sort by timestamp
        filtered_messages = filtered_messages.sort_values('Timestamp', ascending=True)

        # Display messages
        for idx, row in filtered_messages.iterrows():
            timestamp = row['Timestamp']
            user = row['User'] if pd.notna(row['User']) else "Unknown"
            message = row['Message']

            # Create message container
            with st.container():
                col1, col2 = st.columns([1, 5])
                with col1:
                    st.markdown(f"**{user}**")
                    st.caption(timestamp)
                with col2:
                    st.markdown(message)
                st.markdown("---")
    else:
        st.info(f"No messages for {context_type}" + (f" ID: {context_id}" if context_id else ""))

    # Message input
    st.markdown("---")
    st.subheader("✍️ New Message")

    with st.form("chat_form", clear_on_submit=True):
        col1, col2 = st.columns([4, 1])

        with col1:
            user_name = st.text_input("Your Name", value="User")

        with col2:
            st.write("")  # Spacer

        message_text = st.text_area("Message", height=100, placeholder="Type your message here...")

        submitted = st.form_submit_button("Send Message")

        if submitted and message_text:
            # Create new message entry
            new_message = {
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'User': user_name,
                'Message': message_text,
                'Context': context_type,
                'Session_ID': context_id if context_id else ""
            }

            # Append to CSV
            try:
                new_df = pd.DataFrame([new_message])
                new_df.to_csv(chat_log_path, mode='a', header=False, index=False)
                st.success("✅ Message sent!")
                st.rerun()
            except Exception as e:
                st.error(f"Error sending message: {str(e)}")

    # Chat statistics
    st.markdown("---")
    st.subheader("📊 Chat Statistics")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Messages", len(chat_history))

    with col2:
        if len(chat_history) > 0 and 'User' in chat_history.columns:
            unique_users = chat_history['User'].nunique()
            st.metric("Participants", unique_users)
        else:
            st.metric("Participants", 0)

    with col3:
        st.metric("Current Context", f"{context_type}" + (f": {context_id}" if context_id else ""))

    # Export chat history
    st.markdown("---")
    st.subheader("💾 Export")

    if len(filtered_messages) > 0:
        # Export as CSV
        csv = filtered_messages.to_csv(index=False)
        st.download_button(
            label="📥 Download Chat History (CSV)",
            data=csv,
            file_name=f"chat_history_{context_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

        # Export as text
        text_export = ""
        for idx, row in filtered_messages.iterrows():
            text_export += f"[{row['Timestamp']}] {row['User']}: {row['Message']}\n\n"

        st.download_button(
            label="📥 Download Chat History (TXT)",
            data=text_export,
            file_name=f"chat_history_{context_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            mime="text/plain"
        )

    # Quick notes section
    st.markdown("---")
    st.subheader("📝 Quick Notes")

    with st.expander("Add Quick Note"):
        note_text = st.text_area("Note", height=100, placeholder="Quick note or reminder...")

        if st.button("Save Note"):
            if note_text:
                note_entry = {
                    'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'User': 'System',
                    'Message': f"[NOTE] {note_text}",
                    'Context': context_type,
                    'Session_ID': context_id if context_id else ""
                }

                try:
                    note_df = pd.DataFrame([note_entry])
                    note_df.to_csv(chat_log_path, mode='a', header=False, index=False)
                    st.success("✅ Note saved!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error saving note: {str(e)}")

    # Search functionality
    st.markdown("---")
    st.subheader("🔍 Search Messages")

    search_query = st.text_input("Search in messages", "")

    if search_query and len(chat_history) > 0:
        search_results = chat_history[
            chat_history['Message'].str.contains(search_query, case=False, na=False)
        ]

        if len(search_results) > 0:
            st.markdown(f"**Found {len(search_results)} message(s)**")
            st.dataframe(search_results, use_container_width=True, hide_index=True)
        else:
            st.info("No messages found matching your search")
