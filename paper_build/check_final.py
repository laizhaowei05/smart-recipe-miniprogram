from docx import Document
d = Document("基于YOLOv8与多模态输入的智能菜谱小程序设计与实现.docx")
print("inline images:", len(d.inline_shapes))
print("tables:", len(d.tables), "paragraphs:", len(d.paragraphs))
caps = [p.text for p in d.paragraphs if p.text.strip().startswith(("图5.", "图6.", "图3.", "图4."))]
print("figure captions:", caps)
