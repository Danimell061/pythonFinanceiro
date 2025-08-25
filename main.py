import customtkinter as ctk
import tkinter.messagebox
import sqlite3
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np

# Defininicao de cores
cores = {
    "dark": {"bg": "#1e1e1e", "text": "#ffffff", "frame": "#292929", "entry": "#333333", "btn": "#3a7ebf", "btn_hover": "#4a90e2"},
    "light": {"bg": "#f5f5f5", "text": "#000000", "frame": "#ffffff", "entry": "#e0e0e0", "btn": "#0078d7", "btn_hover": "#00aaff"},
}

# Funcao obter cores
def get_cor(tipo):
    tema = ctk.get_appearance_mode().lower()
    return cores["dark" if tema =="dark" else "light"][tipo]

# Conectar ao SQLite
def conectar_db():
    conn = sqlite3.connect("financas.db")
    return conn.cursor(), conn

# Criando tabelas DB
def criar_tabelas():
    cursor, conn = conectar_db()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS servicos(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        servico TEXT NOT NULL,
        valor REAL NOT NULL)
        ''')
    conn.commit()

# Funcao de Adicionar ou editar dados do DB
def adicionar_dados_db(servico, valor, id=None):
    cursor, conn = conectar_db()

    if id is None:
        cursor.execute('''
            INSERT INTO servicos (servico, valor) VALUES (?, ?)    
        ''', (servico, valor))

    else:
        cursor.execute('''
            UPDATE servicos SET servico = ?, valor = ? WHERE id = ?
        ''', (servico, valor, id))

    conn.commit()

# Funcao de Deletar dados do DB
def deletar_dados_db(id):
    cursor, conn = conectar_db()
    cursor.execute('''
        DELETE FROM servicos WHERE id = ?
    ''', (id,))
    conn.commit()

# Funcao de Carregar dados do DB
def carregar_dados_db():
    cursor, conn = conectar_db()
    cursor.execute('''
        SELECT id, servico, valor FROM servicos
    ''')
    return cursor.fetchall()

# Criando Janela Principal
janela = ctk.CTk()
janela.title("Gerenciador de Financias")
janela.geometry("900x700")
janela.minsize(800, 500)
janela.configure(fg_color=get_cor("bg"))

# Criar titulo com emojis
title_lable = ctk.CTkLabel(
    janela,
    text="📊 Gerenciador de Financias 💰",
    font=("Roboto", 28, "bold"),
    text_color=get_cor("text"),
    anchor="center"
)
title_lable.pack(pady=20)

# Criar frames iniciais
cima_frame = ctk.CTkFrame(janela, fg_color=get_cor("frame"))
cima_frame.pack(pady=20, padx=30, fill="x")

# Criar frames para entrada de dados
entrada_frame = ctk.CTkFrame(janela, fg_color=get_cor("frame"))
entrada_frame.pack(pady=10, padx=30, fill="x")

service_entry = ctk.CTkEntry( entrada_frame,
    placeholder_text="Serviço",fg_color=get_cor("entry"),width=250, height=40
)
service_entry.grid(row=0, column=0, padx=10, pady=10)

valor_entry = ctk.CTkEntry( entrada_frame,
    placeholder_text="Valor",fg_color=get_cor("entry"),width=150, height=40
)
valor_entry.grid(row=0, column=1, padx=10, pady=10)

adicionar_button = ctk.CTkButton( entrada_frame, command=lambda:adicionar_dado(),
    text="Adicionar", fg_color="#444444", hover_color="#666666", font=("helvetica", 12, "bold")
)
adicionar_button.grid(row=0, column=2, padx=10, pady=10, ipadx=10)

# Criar frames para area rolavel
scrollable_frame = ctk.CTkScrollableFrame(janela, fg_color=get_cor("frame"), width=500, height=250)
scrollable_frame.pack(pady=20, padx=30, fill="both", expand=True)

# Carregar dados do banco de dados ao iniciar
global valores
valores = carregar_dados_db()
indice_editando = None

# Variavel Gloval para armazenar a label total
total_label = None

# Varauvel Global para armazenar o grafico
grafico_canvas = None

# Atualizar dados na interface
def atualizar_dados():
    global valores
    global total_label
    global grafico_canvas

    # Remover label total(antiga) se existir
    if total_label is not None:
        total_label.destroy()

    for widget in scrollable_frame.winfo_children():
        widget.destroy()

    if not valores:
        return

    def formatar_moeda(valor):
        return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    total_valor = sum(valor for _,_, valor in valores)

    if isinstance(total_valor, (int, float)) and total_valor >= 0:
        total_valor_formatado = formatar_moeda(total_valor)
    else:
        total_valor_formatado = "R$ 0.00"

    total_label = ctk.CTkLabel(
        cima_frame,
        text=f"Total Gasto: R$ {total_valor_formatado}",
        font=("Roboto", 18, "bold"),
        text_color=get_cor("text"),
        anchor="e"
    )
    total_label.pack(pady=10, padx=20, side="right", anchor="n")

    for i, (id, servico, valor) in enumerate(valores):
        porcentagem = (valor / total_valor) * 100 if total_valor > 0 else 0

        frame_ = ctk.CTkFrame(scrollable_frame, fg_color=get_cor("frame"))
        frame_.pack(pady=10, padx=15, fill="x")

        ctk.CTkLabel(frame_, text=servico, width=150, text_color=get_cor("text"),
            fg_color=get_cor("entry")).pack(side="left", padx=5)

        ctk.CTkLabel(frame_, text=f"R$ {valor:.2f}", width=100, text_color=get_cor("text"),
                     fg_color=get_cor("entry")).pack(side="left", padx=5)

        ctk.CTkLabel(frame_, text=f"{porcentagem:.2f}%", width=100, text_color=get_cor("text"),
                     fg_color=get_cor("entry")).pack(side="left", padx=5)

        ctk.CTkButton(frame_, command=lambda i=i: editar_dados(i), text="Editar", fg_color="#444444", hover_color="#666666",
                     font=("helvetica", 12, "bold")).pack(side="right", padx=5)

        ctk.CTkButton(frame_, command=lambda i=i: deletar_dados(i), text="Deletar", fg_color="#444444", hover_color="#666666",
                      font=("helvetica", 12, "bold")).pack(side="right", padx=5)

    # Atualizar gráfico
    atualizar_grafico()

# Adicionar um novo serviço
def adicionar_dado():
    global valores
    global indice_editando
    servico = service_entry.get().strip()
    valor_texto = valor_entry.get().strip()

    if not servico or not valor_texto:
        tkinter.messagebox.showerror("Erro", "Por favor, preencha todos os campos.")
        return
    try:
        valor = float(valor_texto)
    except ValueError:
        tkinter.messagebox.showerror("Erro", "Por favor, insira um valor numerico valido.")
        return

    if indice_editando is not None:
        id = valores[indice_editando][0]
        adicionar_dados_db(servico, valor, id)
        indice_editando = None
        adicionar_button.configure(text="Adicionar", fg_color=get_cor("btn"))
    else:
        adicionar_dados_db(servico, valor)

    # Limpar entradas
    service_entry.delete(0, "end")
    valor_entry.delete(0, "end")

    # recarregar dados
    valores = carregar_dados_db()
    atualizar_dados()

# Editar dados
def editar_dados(indice):
    global indice_editando

    id, servico, valor = valores[indice]
    service_entry.delete(0, "end")
    service_entry.insert(0, servico)

    valor_entry.delete(0, "end")
    valor_entry.insert(0, valor)

    indice_editando = indice
    adicionar_button.configure(text="Salvar Edição", fg_color="green")

# Deletar dados
def deletar_dados(indice):
    global valores
    global indice_editando

    id = valores[indice][0]
    deletar_dados_db(id)

    valores = carregar_dados_db()
    indice_editando = None
    atualizar_dados()

# Função para gerar gráfico
def atualizar_grafico():
    global grafico_canvas
    categorias = [x[1] for x in valores]
    valores_servico = [x[2] for x in valores]

    # Definir uma única cor chumbo profissional para as barras
    cor_unica = '#4B4B4B'  # Cor chumbo profissional

    # Criar o gráfico com estilo profissional
    fig, ax = plt.subplots(figsize=(12, 4), dpi=100)

    # Definir barras horizontais com a mesma cor chumbo para todas
    bars = ax.barh(categorias, valores_servico, color=cor_unica, edgecolor='#ffffff', height=0.7)

    # Ajustes nas barras (bordas mais grossas, mais transparência, etc.)
    for bar in bars:
        bar.set_linewidth(2)  # Aumentar a espessura da borda
        bar.set_alpha(0.9)  # Menos transparência para cores mais fortes
        bar.set_edgecolor('#ffffff')  # Borda branca para as barras

    # Adicionar valores nas barras
    for bar in bars:
        width = bar.get_width()  # Pega a largura da barra (valor)
        ax.text(width + 100, bar.get_y() + bar.get_height() / 2,
                f'R$ {width:,.2f}',  # Exibir valor formatado
                va='center', ha='right', fontsize=10, fontweight='bold', color='black')

    # Configurações de texto e fontes
    ax.set_xlabel('Valor em R$', fontsize=12, fontweight='bold', color='#333333')
    ax.set_ylabel('Serviços', fontsize=12, fontweight='bold', color='#333333')
    ax.set_title('Distribuição dos Serviços', fontsize=16, fontweight='bold', color='#333333')

    # Personalizar os ticks e suas cores
    ax.tick_params(axis='both', labelsize=10, colors='#555555')

    # Definir fundo e borda do gráfico
    ax.set_facecolor('#f4f4f4')
    fig.patch.set_facecolor('#ffffff')  # Fundo branco fora do gráfico

    # Adicionar uma linha horizontal de grade para um efeito mais limpo
    ax.grid(True, which='both', axis='x', linestyle='--', linewidth=0.5, color='#bbbbbb')

    # Remover os limites superiores e direitos do gráfico para uma aparência mais moderna
    ax.spines['right'].set_visible(False)
    ax.spines['top'].set_visible(False)

    # Remover marcação do eixo y
    ax.yaxis.set_ticks_position('none')

    # Redefinir o canvas do gráfico
    if grafico_canvas is not None:
        grafico_canvas.get_tk_widget().destroy()

    # Desenhar o gráfico na interface
    grafico_canvas = FigureCanvasTkAgg(fig, master=scrollable_frame)
    grafico_canvas.draw()
    grafico_canvas.get_tk_widget().pack(pady=20)

# Iniciando a criacao de tabelas
criar_tabelas()

# Carregar dados ao iniciar
valores = carregar_dados_db()

# Chamar a funcao de atualizar dados ao iniciar
atualizar_dados()

# Funcao para iniciar app
janela.mainloop()