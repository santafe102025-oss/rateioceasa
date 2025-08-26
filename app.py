import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from supabase import create_client, Client
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

# Carregar variáveis
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_ANON_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("❌ Erro: SUPABASE_URL ou SUPABASE_ANON_KEY não definidos no .env")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

app = Flask(__name__)
app.secret_key = "super_secret_key"

# ================= HOME =================
@app.route("/")
def home():
    return render_template("home.html")

# ================= CADASTRO =================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        cnpj = request.form["cnpj"]
        nome = request.form["nome"]
        box = request.form["box"]
        email = request.form["email"]
        senha = generate_password_hash(request.form["senha"])

        supabase.table("empresas").insert({
            "cnpj": cnpj,
            "nome": nome,
            "box": box,
            "email": email,
            "senha": senha
        }).execute()

        flash("✅ Empresa cadastrada com sucesso!")
        return redirect(url_for("login"))
    return render_template("register.html")

# ================= LOGIN =================
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        senha = request.form["senha"]

        empresa = supabase.table("empresas").select("*").eq("email", email).execute()
        if empresa.data and check_password_hash(empresa.data[0]["senha"], senha):
            session["empresa_id"] = empresa.data[0]["id"]
            session["nome"] = empresa.data[0]["nome"]
            return redirect(url_for("dashboard"))
        elif email == "admin@ceasa.com" and senha == "admin123":
            session["admin"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("❌ Credenciais inválidas")
    return render_template("login.html")

# ================= DASHBOARD EMPRESA =================
@app.route("/dashboard")
def dashboard():
    if "empresa_id" not in session:
        return redirect(url_for("login"))

    arquivos = supabase.table("arquivos").select("*").eq("empresa_id", session["empresa_id"]).execute()
    return render_template("dashboard.html", arquivos=arquivos.data, nome=session["nome"])

# ================= DASHBOARD ADMIN =================
@app.route("/admin", methods=["GET", "POST"])
def admin_dashboard():
    if "admin" not in session:
        return redirect(url_for("login"))

    empresas = supabase.table("empresas").select("*").execute()

    if request.method == "POST":
        empresa_id = request.form["empresa_id"]
        file = request.files["arquivo"]

        # Upload para bucket do Supabase
        supabase.storage.from_("pdfs").upload(file.filename, file.read())
        url = supabase.storage.from_("pdfs").get_public_url(file.filename)

        supabase.table("arquivos").insert({
            "empresa_id": empresa_id,
            "nome_arquivo": file.filename,
            "url": url
        }).execute()

        flash("✅ Arquivo enviado com sucesso!")

    return render_template("admin_dashboard.html", empresas=empresas.data)

# ================= LOGOUT =================
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
