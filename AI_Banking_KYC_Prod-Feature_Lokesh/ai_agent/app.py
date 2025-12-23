import streamlit as st
from PIL import Image
import pytesseract

st.title('KYC OCR AI Agent')

uploaded_file = st.file_uploader('Upload KYC document')
if uploaded_file:
    img = Image.open(uploaded_file)
    st.image(img, caption='Uploaded Document')
    text = pytesseract.image_to_string(img)
    st.subheader('Extracted Text')
    st.text(text)
