from flask import Flask, request, redirect, session, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
from uuid import uuid4
import os
import sqlite3

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "cofrades-clave-desarrollo-2026")


def db():
    con = sqlite3.connect("cofrades_local.db")
    con.row_factory = sqlite3.Row
    return con

with db() as con:
    con.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS publicaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL,
            mensaje TEXT NOT NULL,
            imagen TEXT
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publicacion_id INTEGER,
            usuario TEXT,
            UNIQUE(publicacion_id, usuario)
        )
    """)
    con.execute("""
        CREATE TABLE IF NOT EXISTS comentarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            publicacion_id INTEGER,
            usuario TEXT,
            mensaje TEXT
        )
    """)

with db() as con:
    columnas = [r["name"] for r in con.execute("PRAGMA table_info(publicaciones)")]
    if "imagen" not in columnas:
        con.execute("ALTER TABLE publicaciones ADD COLUMN imagen TEXT")
    if "fecha" not in columnas:
        con.execute("ALTER TABLE publicaciones ADD COLUMN fecha TEXT")

os.makedirs("static/uploads", exist_ok=True)

HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>COFRADES | La comunidad cofrade</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f0f2f5;color:#202124;font-family:Arial,sans-serif}
header{height:65px;background:#183153;color:white;display:flex;align-items:center;justify-content:space-between;padding:0 5%;position:sticky;top:0;z-index:10;box-shadow:0 2px 8px #0002}
.logo{font-size:27px;font-weight:900;color:#e5c477;letter-spacing:1px}
nav{display:flex;gap:22px}
nav a{color:white;text-decoration:none;font-weight:bold}
nav a:hover{color:#e5c477}
main{max-width:1250px;margin:25px auto;display:grid;grid-template-columns:245px minmax(0,650px) 260px;gap:20px;padding:0 15px}
.card{background:white;border-radius:12px;padding:18px;margin-bottom:16px;box-shadow:0 1px 3px #0001}
.sidebar a{display:block;padding:13px 10px;color:#303b49;text-decoration:none;font-weight:bold;border-radius:8px}
.sidebar a:hover{background:#edf2f8}
h2{font-size:20px;margin-top:0}
h3{margin-top:0}
input,textarea{width:100%;padding:14px;border:1px solid #ddd;border-radius:10px;margin:8px 0;font-size:16px;font-family:inherit}
textarea{min-height:90px;resize:vertical}
button{background:#2463a5;color:white;border:0;padding:12px 23px;border-radius:8px;font-weight:bold;font-size:15px;cursor:pointer}
button:hover{background:#174879}
.post{padding:20px}
.post strong{font-size:16px}
.post p{font-size:16px;line-height:1.6;white-space:pre-wrap}
.post-head{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.avatar{width:43px;height:43px;border-radius:50%;background:#e8edf5;display:flex;align-items:center;justify-content:center;font-size:22px}
.actions{border-top:1px solid #eee;padding-top:13px;display:flex;justify-content:space-around;color:#657386;font-weight:bold}
.actions span{padding:6px}
.welcome{background:#183153;color:white}
.welcome h2{color:#e5c477}
.gold{color:#b18a42}
.muted{color:#758195;font-size:13px}
.right-title{font-size:15px;color:#526174}
footer{text-align:center;color:#8490a0;padding:25px;font-size:13px}
@media(max-width:950px){
main{grid-template-columns:210px minmax(0,650px)}
.rightbar{display:none}
}
@media(max-width:650px){
header{padding:0 13px;height:58px}
.logo{font-size:21px}
nav{gap:12px}
nav a{font-size:13px}
main{display:block;margin:12px auto;padding:0 9px}
.sidebar{display:flex;overflow-x:auto;gap:5px;margin-bottom:12px}
.sidebar .card{display:flex;padding:7px;margin-bottom:8px;white-space:nowrap}
.sidebar h3{display:none}
.sidebar a{padding:10px;font-size:13px}
.card{padding:15px}
}
</style>
</head>
<body>
<header>
<div class="logo">✝ COFRADES</div>
<nav>
<a href="/">Inicio</a>
<a href="/perfil">Mi perfil</a>
<a href="/salir">Salir</a>
</nav>
</header>

<main>
<aside class="sidebar">
<div class="card">
<h3>✝ Mi comunidad</h3>
<a href="/">🏠 Inicio</a>
<a href="/perfil">👤 Mi perfil</a>
<a href="/#publicaciones">📰 Publicaciones</a>
<a href="/#comunidad">⛪ Hermandades</a>
<a href="/#comunidad">🎺 Bandas</a>
<a href="/#comunidad">👥 Comunidad</a>
</div>
</aside>

<section>
{% if usuario %}
<div class="card welcome">
<h2>¡Bienvenido, {{usuario}}!</h2>
<p>Este es tu espacio cofrade.</p>
<a href="/perfil" style="color:#e5c477">Editar mi perfil →</a>
</div>

<div class="card">
<h2>¿Qué quieres compartir?</h2>
<form method="POST" action="/publicar" enctype="multipart/form-data">
<textarea name="mensaje" placeholder="¿Qué está pasando en el mundo cofrade?"></textarea>
<input type="file" name="imagen" accept="image/*">
<button type="submit">Publicar</button>
</form>
</div>
{% else %}
<div class="card welcome">
<h2>Bienvenido a COFRADES</h2>
<p>La comunidad de la Semana Santa.</p>
</div>
<div class="card">
<h2>Iniciar sesión</h2>
<form method="POST" action="/login">
<input name="nombre" placeholder="Usuario o correo electrónico" required>
<input name="password" type="password" placeholder="Contraseña" required>
<button type="submit">Entrar</button>
</form>
<p><a href="/registro">Crear una cuenta nueva</a></p>
</div>
{% endif %}

<h2 id="publicaciones">📰 Últimas publicaciones</h2>
{% for p in publicaciones %}
<div class="card post" id="publicacion-{{p['id']}}">
<div class="post-head">
<div class="avatar">👤</div>
<div>
<strong>{{p['usuario']}}</strong>
<div class="muted">En la comunidad COFRADES</div>
<small class="muted">{{p["fecha"] or "Fecha no disponible"}}</small>
</div>
</div>
<p>{{p['mensaje']}}</p>
{% if p['imagen'] %}
<img src="{{ url_for('static', filename='uploads/' + p['imagen']) }}" style="width:100%;max-height:500px;object-fit:contain;border-radius:12px">
{% endif %}
<div class="actions">
<form method="POST" action="/like/{{p['id']}}">
<button type="submit">❤️ Me gusta ({{p['total_likes']}})</button>
</form>
<form method="POST" action="/comentar/{{p['id']}}">
<input name="mensaje" placeholder="Escribe un comentario..." required>
<button type="submit">💬 Comentar</button>
</form>
<button type="button"
data-url="{{ request.url_root }}#publicacion-{{p['id']}}"
onclick="navigator.share ? navigator.share({title:'COFRADES',url:this.dataset.url}) : (navigator.clipboard ? navigator.clipboard.writeText(this.dataset.url).then(()=>alert('Enlace copiado')) : prompt('Copia el enlace',this.dataset.url))">
↗ Compartir
</button>
</div>
{% for c in p['comentarios'] %}
<div class="muted"><strong>{{c['usuario']}}</strong>: {{c['mensaje']}}</div>
{% endfor %}
</div>
{% else %}
<div class="card">Todavía no hay publicaciones. ¡Sé el primero en compartir!</div>
{% endfor %}
</section>

<aside class="rightbar">
<div class="card" id="comunidad">
<h3 class="right-title">✝ Mundo cofrade</h3>
<p>Hermandades</p>
<p>Bandas de música</p>
<p>Actualidad cofrade</p>
<p>Semana Santa</p>
</div>
<div class="card">
<h3 class="right-title">COFRADES</h3>
<p class="muted">Un punto de encuentro para todos los amantes de la Semana Santa.</p>
</div>
</aside>
</main>
<footer>COFRADES © 2026 · La comunidad de la Semana Santa</footer>
</body>
</html>
"""


@app.route("/")
def inicio():
    publicaciones = []

    with db() as con:
        posts = con.execute(
            "SELECT * FROM publicaciones ORDER BY id DESC"
        ).fetchall()

        for p in posts:
            likes = con.execute(
                "SELECT COUNT(*) AS total FROM likes WHERE publicacion_id=?",
                (p["id"],)
            ).fetchone()["total"]

            comentarios = con.execute(
                "SELECT * FROM comentarios WHERE publicacion_id=? ORDER BY id",
                (p["id"],)
            ).fetchall()

            publicaciones.append({
                "id": p["id"],
                "usuario": p["usuario"],
                "mensaje": p["mensaje"],
                "imagen": p["imagen"],
                "fecha": p["fecha"],
                "total_likes": likes,
                "comentarios": comentarios
            })

    return render_template_string(
        HTML,
        usuario=session.get("usuario"),
        publicaciones=publicaciones
    )


@app.route("/registro", methods=["GET","POST"])
def registro():
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        if len(password) < 8:
            return "Contraseña de al menos 8 caracteres. <a href='/registro'>Volver</a>"
        try:
            with db() as con:
                con.execute(
                    "INSERT INTO usuarios(nombre,email,password) VALUES(?,?,?)",
                    (nombre,email,generate_password_hash(password))
                )
            return redirect("/")
        except sqlite3.IntegrityError:
            return "El usuario o correo ya existe."
    return """
    <body style="background:#111;color:white;font-family:Arial;padding:20px">
    <h1 style="color:#d6b36a">Crear cuenta COFRADES</h1>
    <form method="POST">
    <p>Usuario</p><input name="nombre" required>
    <p>Correo</p><input name="email" type="email" required>
    <p>Contraseña</p><input name="password" type="password" minlength="8" required>
    <button>Registrarme</button>
    </form><a href="/">Volver</a></body>
    """

@app.route("/login", methods=["POST"])
def login():
    nombre = request.form["nombre"].strip()
    password = request.form["password"]
    with db() as con:
        u = con.execute(
            "SELECT * FROM usuarios WHERE nombre=? OR email=?",
            (nombre,nombre.lower())
        ).fetchone()
    if u and check_password_hash(u["password"],password):
        session.clear()
        session["usuario"] = u["nombre"]
        return redirect("/")
    return "Datos incorrectos. <a href='/'>Volver</a>"

@app.route("/salir")
def salir():
    session.clear()
    return redirect("/")

@app.route("/publicar", methods=["POST"])
def publicar():
    if not session.get("usuario"):
        return redirect("/")

    mensaje = request.form.get("mensaje", "").strip()
    archivo = request.files.get("imagen")
    nombre_imagen = None

    if archivo and archivo.filename:
        extension = archivo.filename.rsplit(".", 1)[-1].lower()
        if extension not in ("jpg", "jpeg", "png", "gif", "webp"):
            return "Formato de imagen no permitido", 400

        nombre_imagen = uuid4().hex + "." + extension
        archivo.save(os.path.join("static/uploads", nombre_imagen))

    if mensaje or nombre_imagen:
        with db() as con:
            con.execute(
                "INSERT INTO publicaciones(usuario,mensaje,imagen,fecha) VALUES(?,?,?,CURRENT_TIMESTAMP)",
                (session["usuario"], mensaje, nombre_imagen)
            )

    return redirect("/")

@app.route("/like/<int:pid>", methods=["POST"])
def like(pid):
    if not session.get("usuario"):
        return redirect("/")
    with db() as con:
        existe = con.execute(
            "SELECT id FROM likes WHERE publicacion_id=? AND usuario=?",
            (pid,session["usuario"])
        ).fetchone()
        if existe:
            con.execute("DELETE FROM likes WHERE id=?", (existe["id"],))
        else:
            con.execute(
                "INSERT INTO likes(publicacion_id,usuario) VALUES(?,?)",
                (pid,session["usuario"])
            )
    return redirect("/")

@app.route("/comentar/<int:pid>", methods=["POST"])
def comentar(pid):
    if not session.get("usuario"):
        return redirect("/")
    mensaje = request.form.get("mensaje","").strip()
    if mensaje:
        with db() as con:
            con.execute(
                "INSERT INTO comentarios(publicacion_id,usuario,mensaje) VALUES(?,?,?)",
                (pid,session["usuario"],mensaje)
            )
    return redirect("/")

@app.route("/perfil")
def perfil():
    if not session.get("usuario"):
        return redirect("/")
    return "<h1>Perfil COFRADES</h1><a href='/'>Volver al muro</a>"

if __name__ == "__main__":
    app.run(host="0.0.0.0",port=5000)
