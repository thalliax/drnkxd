from flask import Flask, request, redirect, url_for, render_template
import json

app = Flask(__name__)

ARQUIVO_BEBIDAS = "BEBIDAS.json"
ARQUIVO_REVIEWS = "REVIEWS.json"


def carregar_json(nome_arquivo):
    with open(nome_arquivo, "r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def salvar_json(nome_arquivo, dados):
    with open(nome_arquivo, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=2)


def carregar_bebidas():
    return carregar_json(ARQUIVO_BEBIDAS)


def carregar_reviews():
    return carregar_json(ARQUIVO_REVIEWS)


def salvar_bebidas(bebidas):
    salvar_json(ARQUIVO_BEBIDAS, bebidas)


def salvar_reviews(reviews):
    salvar_json(ARQUIVO_REVIEWS, reviews)


def buscar_bebida_por_id(bebida_id: int):
    bebidas = carregar_bebidas()

    for bebida in bebidas:
        if bebida["id"] == bebida_id:
            return bebida

    return None


def pegar_reviews_da_bebida(bebida_id: int):
    reviews = carregar_reviews()
    return [review for review in reviews if review["bebida_id"] == bebida_id]


def calcular_media(bebida_id: int):
    reviews = pegar_reviews_da_bebida(bebida_id)

    if not reviews:
        return 0

    soma = sum(review["nota"] for review in reviews)
    return round(soma / len(reviews), 1)


def buscar_review_existente(bebida_id: int, usuario: str):
    reviews = carregar_reviews()

    for review in reviews:
        if review["bebida_id"] == bebida_id and review["usuario"].lower() == usuario.lower():
            return review

    return None


def pegar_reviews_do_usuario(usuario: str):
    reviews = carregar_reviews()
    return [review for review in reviews if review["usuario"].lower() == usuario.lower()]


def proximo_id_bebida():
    bebidas = carregar_bebidas()

    if not bebidas:
        return 1

    return max(bebida["id"] for bebida in bebidas) + 1


@app.route("/")
def home():
    bebidas = carregar_bebidas()

    bebidas_destaque = sorted(
        bebidas,
        key=lambda bebida: (
            len(pegar_reviews_da_bebida(bebida["id"])),
            calcular_media(bebida["id"])
        ),
        reverse=True
    )[:6]

    quantidade_reviews = {
        bebida["id"]: len(pegar_reviews_da_bebida(bebida["id"]))
        for bebida in bebidas_destaque
    }

    medias = {
        bebida["id"]: calcular_media(bebida["id"])
        for bebida in bebidas_destaque
    }

    return render_template(
        "home.html",
        bebidas=bebidas_destaque,
        quantidade_reviews=quantidade_reviews,
        medias=medias,
    )


@app.route("/bebidas")
def listar_bebidas():
    bebidas = carregar_bebidas()
    busca = request.args.get("q", "").strip().lower()
    ordenar = request.args.get("ordenar", "nome")

    if busca:
        bebidas_filtradas = [
            bebida for bebida in bebidas
            if busca in bebida["nome"].lower()
            or busca in bebida["categoria"].lower()
            or busca in bebida["pais"].lower()
        ]
    else:
        bebidas_filtradas = bebidas.copy()

    if ordenar == "nota":
        bebidas_filtradas.sort(
            key=lambda bebida: calcular_media(bebida["id"]),
            reverse=True
        )
    elif ordenar == "reviews":
        bebidas_filtradas.sort(
            key=lambda bebida: len(pegar_reviews_da_bebida(bebida["id"])),
            reverse=True
        )
    else:
        bebidas_filtradas.sort(key=lambda bebida: bebida["nome"])

    quantidade_reviews = {
        bebida["id"]: len(pegar_reviews_da_bebida(bebida["id"]))
        for bebida in bebidas_filtradas
    }

    medias = {
        bebida["id"]: calcular_media(bebida["id"])
        for bebida in bebidas_filtradas
    }

    return render_template(
        "bebidas.html",
        bebidas=bebidas_filtradas,
        busca=busca,
        ordenar=ordenar,
        quantidade_reviews=quantidade_reviews,
        medias=medias,
    )


@app.route("/bebidas/<int:bebida_id>")
def detalhe_bebida(bebida_id: int):
    bebida = buscar_bebida_por_id(bebida_id)

    if bebida is None:
        return "Bebida não encontrada", 404

    reviews = pegar_reviews_da_bebida(bebida_id)
    media = calcular_media(bebida_id)

    return render_template(
        "detalhe_bebida.html",
        bebida=bebida,
        reviews=reviews,
        media=media,
        mostrar_formulario=False,
    )


@app.route("/bebidas/<int:bebida_id>/review", methods=["GET", "POST"])
def nova_review(bebida_id: int):
    bebida = buscar_bebida_por_id(bebida_id)

    if bebida is None:
        return "Bebida não encontrada", 404

    erro = ""
    usuario = ""
    nota = ""
    comentario = ""

    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        nota = request.form.get("nota", "").strip()
        comentario = request.form.get("comentario", "").strip()

        if not usuario or not nota or not comentario:
            erro = "Preencha todos os campos."
        else:
            try:
                nota_float = float(nota)

                if nota_float < 0 or nota_float > 5:
                    erro = "A nota precisa estar entre 0 e 5."
                else:
                    reviews = carregar_reviews()
                    review_existente = None

                    for review in reviews:
                        if review["bebida_id"] == bebida_id and review["usuario"].lower() == usuario.lower():
                            review_existente = review
                            break

                    if review_existente:
                        review_existente["nota"] = nota_float
                        review_existente["comentario"] = comentario
                    else:
                        reviews.append(
                            {
                                "bebida_id": bebida_id,
                                "bebida_nome": bebida["nome"],
                                "usuario": usuario,
                                "nota": nota_float,
                                "comentario": comentario,
                            }
                        )

                    salvar_reviews(reviews)
                    return redirect(url_for("detalhe_bebida", bebida_id=bebida_id))

            except ValueError:
                erro = "Digite uma nota numérica válida."

    return render_template(
        "detalhe_bebida.html",
        bebida=bebida,
        reviews=pegar_reviews_da_bebida(bebida_id),
        media=calcular_media(bebida_id),
        erro=erro,
        usuario=usuario,
        nota=nota,
        comentario=comentario,
        mostrar_formulario=True,
    )


@app.route("/reviews")
def ver_reviews():
    reviews = carregar_reviews()
    return render_template("reviews.html", reviews=reviews)


@app.route("/usuarios/<nome_usuario>")
def perfil_usuario(nome_usuario: str):
    reviews_usuario = pegar_reviews_do_usuario(nome_usuario)

    if not reviews_usuario:
        return render_template(
            "perfil.html",
            usuario=nome_usuario,
            reviews=[],
            quantidade=0,
            media_usuario=0,
        )

    quantidade = len(reviews_usuario)
    soma_notas = sum(review["nota"] for review in reviews_usuario)
    media_usuario = round(soma_notas / quantidade, 1)

    return render_template(
        "perfil.html",
        usuario=nome_usuario,
        reviews=reviews_usuario,
        quantidade=quantidade,
        media_usuario=media_usuario,
    )


@app.route("/bebidas/nova", methods=["GET", "POST"])
def nova_bebida():
    erro = ""
    nome = ""
    categoria = ""
    pais = ""

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        categoria = request.form.get("categoria", "").strip()
        pais = request.form.get("pais", "").strip()

        if not nome or not categoria or not pais:
            erro = "Preencha todos os campos."
        else:
            bebidas = carregar_bebidas()

            bebida_existente = next(
                (
                    bebida for bebida in bebidas
                    if bebida["nome"].lower() == nome.lower()
                ),
                None
            )

            if bebida_existente:
                erro = "Essa bebida já existe."
            else:
                nova_bebida = {
                    "id": proximo_id_bebida(),
                    "nome": nome,
                    "categoria": categoria,
                    "pais": pais,
                }

                bebidas.append(nova_bebida)
                salvar_bebidas(bebidas)

                return redirect(url_for("detalhe_bebida", bebida_id=nova_bebida["id"]))

    return render_template(
        "nova_bebida.html",
        erro=erro,
        nome=nome,
        categoria=categoria,
        pais=pais,
    )


if __name__ == "__main__":
    app.run(debug=True)