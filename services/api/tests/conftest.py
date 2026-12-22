import os

# Harus di-set sebelum interviewbantu_api diimpor: tes tidak boleh menulis file DB atau memanggil Gemini.
os.environ["IB_DB_PATH"] = ":memory:"
os.environ["IB_INTERVIEWER"] = "script"
