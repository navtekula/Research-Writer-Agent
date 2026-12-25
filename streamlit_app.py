import requests
import streamlit as st
from agents.file_handler import getContext

st.title("Research Writer Agent")

topic = st.text_input("Enter Topic")

uploaded_file = st.file_uploader("Choose a PDF file", type="pdf")
if st.button("Upload PDF"):
    with st.spinner("Uploading and processing PDF..."):
        if uploaded_file is not None:
            with open("temp_uploaded.pdf", "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            try:
                response = requests.post(
                    "http://localhost:8000/process_pdf",
                    files={"file": open("temp_uploaded.pdf", "rb")}
                )
                
                if response.status_code == 200:
                    st.success("PDF processed and chunks saved to database successfully!")
                    print(f"DEBUG: PDF processed successfully. Response: {response.json()}")
                else:
                    st.error(f"Error processing PDF: {response.status_code} - {response.text}")
                    print(f"DEBUG: Error processing PDF. Status code: {response.status_code}, Response: {response.text}")
            except Exception as e:
                st.error(f"Connection error: {str(e)}\n\nMake sure the API server is running on http://localhost:8000")


if st.button("Generate"):
    with st.spinner("Generating content..."):
        try:
            context_list = getContext(topic) if topic else []
            context_str = "\n".join(context_list) if context_list else "No additional context provided"
            
            print(f"DEBUG: Topic={topic}, Context={context_str}")
            
            response = requests.post(
                "http://localhost:8000/generate",
                params={
                    "topic": topic,
                    "context": context_str
                }
            )

            if response.status_code == 200:
                data = response.json()
                result = data.get("result", data)
                
                st.subheader("Final Article")
                st.write(result.get("edited", result.get("article", "No article generated")))

                st.subheader("Evaluation")
                st.json(result.get("evaluation", {}))
                
                with st.expander("View Full Response"):
                    st.json(data)
            else:
                st.error(f"Error: {response.status_code} - {response.text}")
        except Exception as e:
            st.error(f"Connection error: {str(e)}\n\nMake sure the API server is running on http://localhost:8000")