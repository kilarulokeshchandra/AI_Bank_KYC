# import pytesseract
# from PIL import Image
# import os
# import cv2
# import numpy as np


# def _preprocess_pil_image(pil_img):
#     # convert PIL image to OpenCV format
#     img = np.array(pil_img)
#     if img.ndim == 3:
#         img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

#     # convert to grayscale
#     gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img

#     # upscale if small to improve OCR
#     h, w = gray.shape[:2]
#     target_h = max(1000, h)
#     if h < target_h:
#         scale = target_h / h
#         gray = cv2.resize(gray, (int(w * scale), target_h), interpolation=cv2.INTER_LINEAR)

#     # denoise
#     gray = cv2.fastNlMeansDenoising(gray, None, h=10)

#     # apply adaptive thresholding
#     gray = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
#                                  cv2.THRESH_BINARY, 15, 8)

#     return gray


# def _ocr_image(img_array):
#     # pass OEM 1 (LSTM), PSM 6 (assume a block of text)
#     config = '--oem 1 --psm 6'
#     try:
#         return pytesseract.image_to_string(img_array, config=config, lang='eng')
#     except Exception:
#         return ''


# def extract_text(path):
#     """Extract text from an image or PDF file with preprocessing to improve OCR accuracy.

#     Returns extracted text or an error message starting with 'OCR failed:'.
#     """
#     try:
#         if path.lower().endswith('.pdf'):
#             from pdf2image import convert_from_path
#             pages = convert_from_path(path, dpi=300)
#             texts = []
#             for page in pages:
#                 proc = _preprocess_pil_image(page)
#                 texts.append(_ocr_image(proc))
#             return "\n".join(t for t in texts if t)
#         else:
#             pil = Image.open(path)
#             proc = _preprocess_pil_image(pil)
#             return _ocr_image(proc)
#     except Exception as e:
#         return f'OCR failed: {e}'
