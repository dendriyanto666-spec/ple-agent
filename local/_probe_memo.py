import docx, sys

pairs = [("pristine", "ple-agent/artifacts/permission-to-operate-memo/files/filesystem/Corwyn_PTO_Memo.docx"),
         ("dev29", "runs/dev29-permission-to-operate-memo/files/Corwyn_PTO_Memo.docx")]

for label, p in pairs:
    d = docx.Document(p)
    txt = "\n".join(x.text for x in d.paragraphs)
    print(label, "paras", len(d.paragraphs), "tables", len(d.tables), "chars", len(txt))
    for kw in ("cannot issue", "can issue", "08/04/2025", "TCS-02", "To be drafted"):
        print("   ", kw, txt.count(kw))
    print("   head:", txt.strip()[:200].replace("\n", " | "))
