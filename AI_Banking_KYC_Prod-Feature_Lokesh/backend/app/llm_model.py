import openai
import os
from azure.core.credentials import AzureKeyCredential
from azure.ai.formrecognizer import DocumentAnalysisClient

# Azure Form Recognizer endpoint and key (set these as environment variables for security)
AZURE_FORM_RECOGNIZER_ENDPOINT = os.getenv("AZURE_FORM_RECOGNIZER_ENDPOINT")
AZURE_FORM_RECOGNIZER_KEY = os.getenv("AZURE_FORM_RECOGNIZER_KEY")

# Model selection for GenAI Lab/Azure OpenAI
AVAILABLE_MODELS = [
    "azure/genailab-maas-gpt-35-turbo",
    "azure/genailab-maas-gpt-4o",
    "azure/genailab-maas-gpt-4o-mini",
    "azure/genailab-maas-text-embedding-3-large",
    "azure/genailab-maas-whisper",
    "azure_ai/genailab-maas-DeepSeek-R1",
    "azure_ai/genailab-maas-DeepSeek-V3-0324",
    "azure_ai/genailab-maas-Llama-3.2-90B-Vision-Instruct",
    "azure_ai/genailab-maas-Llama-3.3-70B-Instruct",
    "azure_ai/genailab-maas-Llama-4-Maverick-17B-128E-Instruct-FP8",
    "azure_ai/genailab-maas-Phi-3.5-vision-instruct",
    "azure_ai/genailab-maas-Phi-4-reasonin"
]

OPENAI_API_KEY = "sk-FNkll2S7e5JRdhqwT_VjSg"

def extract_text_from_image_or_pdf(file_path):
    """
    Extract text from an image or PDF using Azure Form Recognizer.
    """
    if not AZURE_FORM_RECOGNIZER_ENDPOINT or not AZURE_FORM_RECOGNIZER_KEY:
        return {"error": "Azure Form Recognizer endpoint/key not set in environment variables."}
    client = DocumentAnalysisClient(
        endpoint=AZURE_FORM_RECOGNIZER_ENDPOINT,
        credential=AzureKeyCredential(AZURE_FORM_RECOGNIZER_KEY)
    )
    with open(file_path, "rb") as f:
        poller = client.begin_analyze_document("prebuilt-document", document=f)
        result = poller.result()
        text = " ".join([p.content for p in result.paragraphs])
        return text

def extract_fields_with_llm(ocr_text, model_name="gpt-3.5-turbo"):
    """
    Extract KYC fields from OCR text using OpenAI LLM.
    """
    if not OPENAI_API_KEY:
        return {"error": "OpenAI API key not set."}
    openai.api_key = OPENAI_API_KEY
    prompt = (
        "Extract the following fields from the OCR text of an Indian KYC document: "
        "Document Type, Name, Date of Birth, Document Number, Address. "
        "Return a JSON object with these fields. OCR text: " + ocr_text
    )
    try:
        response = openai.ChatCompletion.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=512
        )
        content = response.choices[0].message['content']
        return content
    except Exception as e:
        return {"error": str(e)}

# Example usage:
# text = extract_text_from_image_or_pdf("/path/to/file.jpg")
# fields = extract_fields_with_llm(text, model_name="azure/genailab-maas-gpt-4o")
# print(fields)