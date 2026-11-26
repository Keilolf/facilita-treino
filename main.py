import os
import sqlite3
import unicodedata
from contextlib import closing
from pathlib import Path

CATALOGO = {
    'Peito': ['Supino reto com barra', 'Supino reto com halteres', 'Supino inclinado com barra', 'Supino inclinado com halteres', 'Supino declinado com barra', 'Supino na máquina', 'Crucifixo reto com halteres', 'Crucifixo na máquina (voador)', 'Crossover na polia', 'Flexão de braços'],
    'Costas': ['Puxada alta pela frente', 'Puxada alta supinada', 'Puxada alta com pegada neutra', 'Remada baixa', 'Remada curvada com barra', 'Remada unilateral com halter', 'Remada na máquina', 'Remada cavalinho', 'Barra fixa', 'Pullover na polia'],
    'Ombros': ['Desenvolvimento com halteres', 'Desenvolvimento na máquina', 'Elevação lateral com halteres', 'Elevação lateral na polia', 'Elevação lateral na máquina', 'Elevação frontal com halteres', 'Crucifixo inverso na máquina'],
    'Bíceps': ['Rosca direta com barra', 'Rosca direta com halteres', 'Rosca alternada', 'Rosca martelo', 'Rosca Scott', 'Rosca concentrada', 'Rosca na polia'],
    'Tríceps': ['Tríceps na polia com barra', 'Tríceps na polia com corda', 'Tríceps testa com barra', 'Tríceps francês com halter', 'Tríceps coice', 'Tríceps na máquina', 'Tríceps unilateral na polia'],
    'Antebraços': ['Flexão de punhos', 'Extensão de punhos', 'Rosca inversa com barra', 'Flexão de punhos na polia'],
    'Abdômen': ['Abdominal tradicional', 'Abdominal na máquina', 'Abdominal infra', 'Abdominal oblíquo', 'Prancha frontal', 'Prancha lateral'],
    'Lombar': ['Extensão lombar no banco', 'Extensão lombar na máquina', 'Extensão alternada de braços e pernas em quatro apoios'],
    'Quadríceps': ['Agachamento livre', 'Agachamento no Smith', 'Agachamento Hack', 'Leg press 45°', 'Leg press horizontal', 'Cadeira extensora', 'Avanço', 'Agachamento búlgaro'],
    'Posteriores de coxa': ['Mesa flexora', 'Cadeira flexora', 'Flexora em pé', 'Stiff com halteres', 'Levantamento terra romeno com barra'],
    'Glúteos': ['Elevação pélvica com barra', 'Elevação pélvica na máquina', 'Ponte de glúteos', 'Extensão de quadril na polia', 'Extensão de quadril na máquina', 'Extensão de quadril em quatro apoios'],
    'Panturrilhas': ['Panturrilha em pé na máquina', 'Panturrilha sentada', 'Panturrilha no leg press', 'Panturrilha unilateral'],
    'Adutores': ['Cadeira adutora', 'Adução de quadril na polia', 'Adução de quadril deitado'],
    'Abdutores': ['Cadeira abdutora', 'Abdução de quadril na polia', 'Abdução de quadril deitado'],
    'Trapézio': ['Encolhimento com barra', 'Encolhimento com halteres', 'Encolhimento na máquina'],
}
TABELAS = ('grupos_musculares', 'exercicios', 'modelos_treino', 'modelo_exercicios', 'sessoes', 'sessao_exercicios')

SQL = (
    """CREATE TABLE grupos_musculares (
        id INTEGER PRIMARY KEY, nome TEXT NOT NULL UNIQUE
    )""",
    """CREATE TABLE exercicios (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
        nome_normalizado TEXT NOT NULL UNIQUE CHECK (length(nome_normalizado) > 0),
        grupo_muscular_id INTEGER NOT NULL,
        predefinido INTEGER NOT NULL DEFAULT 0 CHECK (predefinido IN (0, 1)),
        arquivado INTEGER NOT NULL DEFAULT 0 CHECK (arquivado IN (0, 1)),
        CHECK (predefinido = 0 OR arquivado = 0),
        FOREIGN KEY (grupo_muscular_id) REFERENCES grupos_musculares(id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE modelos_treino (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT NOT NULL CHECK (length(trim(nome)) > 0),
        nome_normalizado TEXT NOT NULL CHECK (length(nome_normalizado) > 0),
        arquivado INTEGER NOT NULL DEFAULT 0 CHECK (arquivado IN (0, 1))
    )""",
    """CREATE UNIQUE INDEX idx_modelos_nome_ativo ON modelos_treino(nome_normalizado) WHERE arquivado = 0""",
    """CREATE TABLE modelo_exercicios (
        modelo_id INTEGER NOT NULL,
        exercicio_id INTEGER NOT NULL,
        ordem INTEGER NOT NULL CHECK (typeof(ordem) = 'integer' AND ordem > 0),
        series INTEGER CHECK (series IS NULL OR (typeof(series) = 'integer' AND series >= 0)),
        repeticoes INTEGER CHECK (repeticoes IS NULL OR (typeof(repeticoes) = 'integer' AND repeticoes >= 0)),
        carga INTEGER CHECK (carga IS NULL OR (typeof(carga) = 'integer' AND carga >= 0)),
        PRIMARY KEY (modelo_id, exercicio_id), UNIQUE (modelo_id, ordem),
        FOREIGN KEY (modelo_id) REFERENCES modelos_treino(id) ON DELETE RESTRICT,
        FOREIGN KEY (exercicio_id) REFERENCES exercicios(id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE sessoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        modelo_id INTEGER NOT NULL,
        FOREIGN KEY (modelo_id) REFERENCES modelos_treino(id) ON DELETE RESTRICT
    )""",
    """CREATE TABLE sessao_exercicios (
        sessao_id INTEGER NOT NULL,
        exercicio_id INTEGER NOT NULL,
        ordem INTEGER NOT NULL CHECK (typeof(ordem) = 'integer' AND ordem > 0),
        series INTEGER NOT NULL CHECK (typeof(series) = 'integer' AND series >= 0),
        repeticoes INTEGER NOT NULL CHECK (typeof(repeticoes) = 'integer' AND repeticoes >= 0),
        carga INTEGER NOT NULL CHECK (typeof(carga) = 'integer' AND carga >= 0),
        PRIMARY KEY (sessao_id, exercicio_id), UNIQUE (sessao_id, ordem),
        FOREIGN KEY (sessao_id) REFERENCES sessoes(id) ON DELETE RESTRICT,
        FOREIGN KEY (exercicio_id) REFERENCES exercicios(id) ON DELETE RESTRICT
    )""",
    """CREATE INDEX idx_historico_exercicio ON sessao_exercicios(exercicio_id, sessao_id DESC)""",
)


def normalizar_nome(nome):
    texto = unicodedata.normalize('NFD', nome)
    texto = ''.join(c for c in texto if not unicodedata.combining(c))
    return ' '.join(texto.casefold().split())


def caminho_banco():
    pasta = Path(os.environ.get('FLET_APP_STORAGE_DATA') or (Path(__file__).resolve().parent / '.flet' / 'storage' / 'data'))
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / 'facilita_treino.db'


def conectar(caminho):
    conexao = sqlite3.connect(caminho)
    conexao.execute('PRAGMA foreign_keys = ON')
    return conexao


def inicializar_banco(caminho):
    # Cria o esquema e o catálogo inicial atomicamente, sem sobrescrever dados.
    with closing(conectar(caminho)) as conexao, conexao:
        conexao.execute('BEGIN IMMEDIATE')
        existentes = {r[0] for r in conexao.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )}
        if existentes:
            if existentes != set(TABELAS):
                raise RuntimeError('Estrutura existente incompatível. Nenhum dado foi apagado.')
            return False
        for comando in SQL:
            conexao.execute(comando)
        for grupo_id, (grupo, exercicios) in enumerate(CATALOGO.items(), 1):
            conexao.execute('INSERT INTO grupos_musculares(id, nome) VALUES (?, ?)', (grupo_id, grupo))
            conexao.executemany(
                'INSERT INTO exercicios(nome, nome_normalizado, grupo_muscular_id, predefinido) VALUES (?, ?, ?, 1)',
                [(nome, normalizar_nome(nome), grupo_id) for nome in exercicios],
            )
        return True


def verificar_banco(caminho):
    with closing(conectar(caminho)) as conexao:
        contagens = {t: conexao.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in TABELAS}
        integridade = conexao.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        chaves = not conexao.execute('PRAGMA foreign_key_check').fetchall()
        predefinidos = conexao.execute('SELECT COUNT(*) FROM exercicios WHERE predefinido = 1').fetchone()[0]
        return contagens, integridade and chaves and predefinidos == 86 and contagens['grupos_musculares'] == 15


class ErroCatalogo(ValueError):
    pass


class NomeDuplicado(ErroCatalogo):
    def __init__(self, registro):
        self.registro = registro
        super().__init__('Já existe um exercício com esse nome.')


def grupos_musculares(caminho):
    with closing(conectar(caminho)) as con:
        return sorted(con.execute('SELECT id, nome FROM grupos_musculares').fetchall(),
                      key=lambda r: normalizar_nome(r[1]))


CONSULTA_EXERCICIOS = '''SELECT e.id, e.nome, e.nome_normalizado,
    e.grupo_muscular_id, g.nome AS grupo, e.predefinido, e.arquivado
    FROM exercicios e JOIN grupos_musculares g ON g.id = e.grupo_muscular_id'''


def consultar_exercicios(caminho, arquivado=False, pesquisa='', grupo_id=None):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        sql = CONSULTA_EXERCICIOS + ' WHERE e.arquivado = ?'
        args = [int(arquivado)]
        if grupo_id is not None:
            sql += ' AND e.grupo_muscular_id = ?'
            args.append(grupo_id)
        sql += ' AND instr(e.nome_normalizado, ?) > 0' if normalizar_nome(pesquisa) else ''
        if normalizar_nome(pesquisa):
            args.append(normalizar_nome(pesquisa))
        sql += ' ORDER BY e.nome_normalizado, e.id'
        return [dict(r) for r in con.execute(sql, args)]


def obter_exercicio(caminho, exercicio_id):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        r = con.execute(CONSULTA_EXERCICIOS + ' WHERE e.id = ?', (exercicio_id,)).fetchone()
        if r is None:
            raise ErroCatalogo('Exercício não encontrado.')
        return dict(r)


def salvar_exercicio(caminho, nome, grupo_id, exercicio_id=None):
    nome = ' '.join(nome.split())
    normalizado = normalizar_nome(nome)
    if not normalizado:
        raise ErroCatalogo('Informe o nome do exercício.')
    with closing(conectar(caminho)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute('BEGIN IMMEDIATE')
        if not con.execute('SELECT id FROM grupos_musculares WHERE id = ?', (grupo_id,)).fetchone():
            raise ErroCatalogo('Selecione um grupo muscular.')
        if exercicio_id is not None:
            atual = con.execute('SELECT predefinido, arquivado FROM exercicios WHERE id = ?', (exercicio_id,)).fetchone()
            if atual is None or atual['predefinido'] or atual['arquivado']:
                raise ErroCatalogo('Este exercício não pode ser editado.')
        existente = con.execute(CONSULTA_EXERCICIOS + ' WHERE e.nome_normalizado = ?', (normalizado,)).fetchone()
        if existente is not None and existente['id'] != exercicio_id:
            raise NomeDuplicado(dict(existente))
        if exercicio_id is None:
            return con.execute('INSERT INTO exercicios(nome, nome_normalizado, grupo_muscular_id) VALUES (?, ?, ?)',
                               (nome, normalizado, grupo_id)).lastrowid
        con.execute('UPDATE exercicios SET nome = ?, nome_normalizado = ?, grupo_muscular_id = ? WHERE id = ?',
                    (nome, normalizado, grupo_id, exercicio_id))
        return exercicio_id


def alterar_arquivamento(caminho, exercicio_id, arquivar):
    with closing(conectar(caminho)) as con, con:
        con.execute('BEGIN IMMEDIATE')
        atual = con.execute('SELECT predefinido, arquivado FROM exercicios WHERE id = ?', (exercicio_id,)).fetchone()
        if atual is None or atual[0]:
            raise ErroCatalogo('Este exercício não pode ser arquivado ou restaurado.')
        if atual[1] == int(arquivar):
            raise ErroCatalogo('O exercício já está nessa situação.')
        con.execute('UPDATE exercicios SET arquivado = ? WHERE id = ?', (int(arquivar), exercicio_id))


class ErroTreino(ValueError):
    pass


class NomeTreinoDuplicado(ErroTreino):
    pass


def valor_opcional(valor, rotulo):
    if valor is None or valor == '':
        return None
    if type(valor) is int:
        numero = valor
    elif isinstance(valor, str) and valor.isascii() and valor.isdigit():
        # Limita a conversão a 19 dígitos antes de validar o intervalo de 64 bits.
        digitos = valor.lstrip('0') or '0'
        if len(digitos) > 19:
            raise ErroTreino(f'{rotulo}: valor muito grande.')
        numero = int(digitos)
    else:
        raise ErroTreino(f'{rotulo}: informe um número inteiro não negativo ou deixe em branco.')
    if not 0 <= numero <= 9223372036854775807:
        raise ErroTreino(f'{rotulo}: informe um inteiro não negativo dentro do limite de armazenamento.')
    return numero


def consultar_modelos(caminho, arquivado=False):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute('''SELECT m.id, m.nome, m.arquivado,
            COUNT(me.exercicio_id) AS quantidade
            FROM modelos_treino m LEFT JOIN modelo_exercicios me ON me.modelo_id = m.id
            WHERE m.arquivado = ? GROUP BY m.id ORDER BY m.id''', (int(arquivado),))]


def obter_modelo(caminho, modelo_id):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        r = con.execute('SELECT id, nome, arquivado FROM modelos_treino WHERE id = ?', (modelo_id,)).fetchone()
        if r is None:
            raise ErroTreino('Modelo de treino não encontrado.')
        modelo = dict(r)
        modelo['exercicios'] = [dict(e) for e in con.execute('''SELECT me.exercicio_id, me.ordem,
            me.series, me.repeticoes, me.carga, e.nome, e.arquivado, g.nome AS grupo
            FROM modelo_exercicios me JOIN exercicios e ON e.id = me.exercicio_id
            JOIN grupos_musculares g ON g.id = e.grupo_muscular_id
            WHERE me.modelo_id = ? ORDER BY me.ordem''', (modelo_id,))]
        return modelo


def validar_nome_modelo(con, nome, modelo_id=None):
    nome = ' '.join(nome.split())
    normalizado = normalizar_nome(nome)
    if not normalizado:
        raise ErroTreino('Informe o nome do treino.')
    existe = con.execute('SELECT id FROM modelos_treino WHERE nome_normalizado = ? AND arquivado = 0', (normalizado,)).fetchone()
    if existe and existe[0] != modelo_id:
        raise NomeTreinoDuplicado('Já existe um treino ativo com esse nome. Informe outro nome.')
    return nome, normalizado


def salvar_modelo(caminho, nome, itens, modelo_id=None):
    if not itens:
        raise ErroTreino('Adicione pelo menos um exercício ao treino.')
    ids = [i['exercicio_id'] for i in itens]
    ordens = [i['ordem'] for i in itens]
    if len(set(ids)) != len(ids) or len(set(ordens)) != len(ordens):
        raise ErroTreino('Não é permitido repetir exercícios ou posições no mesmo treino.')
    if any(type(o) is not int or o <= 0 for o in ordens):
        raise ErroTreino('Ordem dos exercícios inválida.')
    linhas = [(i['exercicio_id'], i['ordem'], *(valor_opcional(i.get(c), f'{i.get("nome", "Exercício")} / {r}')
                for c, r in [('series', 'Séries'), ('repeticoes', 'Repetições'), ('carga', 'Carga')])) for i in itens]
    with closing(conectar(caminho)) as con, con:
        con.execute('BEGIN IMMEDIATE')
        nome, normalizado = validar_nome_modelo(con, nome, modelo_id)
        antigos = set()
        if modelo_id is not None:
            r = con.execute('SELECT arquivado FROM modelos_treino WHERE id = ?', (modelo_id,)).fetchone()
            if r is None or r[0]:
                raise ErroTreino('Este treino não pode ser editado.')
            antigos = {r[0] for r in con.execute('SELECT exercicio_id FROM modelo_exercicios WHERE modelo_id = ?', (modelo_id,))}
        for i in ids:
            r = con.execute('SELECT arquivado FROM exercicios WHERE id = ?', (i,)).fetchone()
            if r is None or (r[0] and i not in antigos):
                raise ErroTreino('Não é possível adicionar um exercício arquivado ou inexistente.')
        if modelo_id is None:
            modelo_id = con.execute('INSERT INTO modelos_treino(nome, nome_normalizado) VALUES (?, ?)', (nome, normalizado)).lastrowid
        else:
            con.execute('UPDATE modelos_treino SET nome = ?, nome_normalizado = ? WHERE id = ?', (nome, normalizado, modelo_id))
            # O histórico referencia sessões e exercícios, não os vínculos atuais do modelo.
            con.execute('DELETE FROM modelo_exercicios WHERE modelo_id = ?', (modelo_id,))
        con.executemany('''INSERT INTO modelo_exercicios(modelo_id, exercicio_id, ordem, series, repeticoes, carga)
            VALUES (?, ?, ?, ?, ?, ?)''', [(modelo_id, *linha) for linha in linhas])
        return modelo_id


def alterar_arquivamento_modelo(caminho, modelo_id, arquivar, novo_nome=None):
    with closing(conectar(caminho)) as con, con:
        con.execute('BEGIN IMMEDIATE')
        r = con.execute('SELECT nome, arquivado FROM modelos_treino WHERE id = ?', (modelo_id,)).fetchone()
        if r is None or r[1] == int(arquivar):
            raise ErroTreino('O treino não está disponível para essa operação.')
        if arquivar:
            con.execute('UPDATE modelos_treino SET arquivado = 1 WHERE id = ?', (modelo_id,))
        else:
            nome, normalizado = validar_nome_modelo(con, r[0] if novo_nome is None else novo_nome, modelo_id)
            con.execute('UPDATE modelos_treino SET arquivado = 0, nome = ?, nome_normalizado = ? WHERE id = ?', (nome, normalizado, modelo_id))


class ErroSessao(ErroTreino):
    pass


def preparar_sessao(caminho, modelo_id):
    modelo = obter_modelo(caminho, modelo_id)
    if modelo['arquivado']:
        raise ErroSessao('Este treino está arquivado.')
    itens = [dict(i) for i in modelo['exercicios'] if not i['arquivado']]
    if not itens:
        raise ErroSessao('Este treino não possui exercícios ativos.')
    return {'id': modelo_id, 'nome': modelo['nome'], 'itens': itens,
            'proxima_ordem': max(i['ordem'] for i in modelo['exercicios']) + 1,
            'salvando': False, 'concluida': False, 'expandidos': set()}


def salvar_sessao(caminho, modelo_id, itens):
    if not itens:
        raise ErroSessao('Não é possível salvar uma sessão sem exercícios.')
    ids = [i['exercicio_id'] for i in itens]
    ordens = [i['ordem'] for i in itens]
    if len(set(ids)) != len(ids) or len(set(ordens)) != len(ordens):
        raise ErroSessao('Existem exercícios ou posições repetidos.')
    if any(type(o) is not int or o <= 0 for o in ordens):
        raise ErroSessao('Ordem dos exercícios inválida.')
    linhas = []
    for i in itens:
        valores = [valor_opcional(i.get(c), f'{i.get("nome", "Exercício")} / {r}')
                   for c, r in [('series', 'Séries'), ('repeticoes', 'Repetições'), ('carga', 'Carga')]]
        linhas.append((i['exercicio_id'], i['ordem'], *(0 if v is None else v for v in valores)))
    # A sessão e as alterações do modelo devem ser confirmadas na mesma transação.
    with closing(conectar(caminho)) as con, con:
        con.execute('BEGIN IMMEDIATE')
        modelo = con.execute('SELECT arquivado FROM modelos_treino WHERE id = ?', (modelo_id,)).fetchone()
        if modelo is None or modelo[0]:
            raise ErroSessao('Este treino não está disponível.')
        associados = {i: (o, a) for i, o, a in con.execute('''SELECT me.exercicio_id, me.ordem, e.arquivado
            FROM modelo_exercicios me JOIN exercicios e ON e.id = me.exercicio_id
            WHERE me.modelo_id = ?''', (modelo_id,))}
        ativos = {i for i, (_, a) in associados.items() if not a}
        if not ativos or not ativos.issubset(ids):
            raise ErroSessao('Os exercícios ativos do modelo foram alterados. Cancele e inicie novamente.')
        ultima_ordem = max((o for o, a in associados.values()), default=0)
        for i, ordem, *_ in linhas:
            r = con.execute('SELECT arquivado FROM exercicios WHERE id = ?', (i,)).fetchone()
            if r is None or r[0]:
                raise ErroSessao('Um exercício está arquivado ou indisponível.')
            if i in associados and ordem != associados[i][0]:
                raise ErroSessao('A ordem do modelo foi alterada. Inicie uma nova sessão.')
            if i not in associados and ordem <= ultima_ordem:
                raise ErroSessao('Novos exercícios devem ficar no final do modelo.')
        sessao_id = con.execute('INSERT INTO sessoes(modelo_id) VALUES (?)', (modelo_id,)).lastrowid
        for i, ordem, series, reps, carga in sorted(linhas, key=lambda r: r[1]):
            con.execute('''INSERT INTO sessao_exercicios(sessao_id, exercicio_id, ordem, series, repeticoes, carga)
                VALUES (?, ?, ?, ?, ?, ?)''', (sessao_id, i, ordem, series, reps, carga))
            if i in associados:
                con.execute('''UPDATE modelo_exercicios SET series = ?, repeticoes = ?, carga = ?
                    WHERE modelo_id = ? AND exercicio_id = ?''', (series, reps, carga, modelo_id, i))
            else:
                con.execute('''INSERT INTO modelo_exercicios(modelo_id, exercicio_id, ordem, series, repeticoes, carga)
                    VALUES (?, ?, ?, ?, ?, ?)''', (modelo_id, i, ordem, series, reps, carga))
        return sessao_id


# O arquivamento não restringe as consultas históricas.
def consultar_historico_exercicio(caminho, exercicio_id):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute('''SELECT sessao_id, series, repeticoes, carga
            FROM sessao_exercicios WHERE exercicio_id = ? ORDER BY sessao_id DESC''', (exercicio_id,))]


def consultar_historico_geral(caminho):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("""SELECT s.id, s.modelo_id, m.nome,
            COUNT(se.exercicio_id) AS quantidade
            FROM sessoes s JOIN modelos_treino m ON m.id = s.modelo_id
            LEFT JOIN sessao_exercicios se ON se.sessao_id = s.id
            GROUP BY s.id, s.modelo_id, m.nome ORDER BY s.id DESC""")]


def obter_sessao(caminho, sessao_id):
    with closing(conectar(caminho)) as con:
        con.row_factory = sqlite3.Row
        r = con.execute("""SELECT s.id, s.modelo_id, m.nome
            FROM sessoes s JOIN modelos_treino m ON m.id = s.modelo_id
            WHERE s.id = ?""", (sessao_id,)).fetchone()
        if r is None:
            raise ErroSessao('Sessão não encontrada.')
        sessao = dict(r)
        sessao['exercicios'] = [dict(i) for i in con.execute("""SELECT se.exercicio_id,
            e.nome, se.ordem, se.series, se.repeticoes, se.carga
            FROM sessao_exercicios se JOIN exercicios e ON e.id = se.exercicio_id
            WHERE se.sessao_id = ? ORDER BY se.ordem""", (sessao_id,))]
        sessao['quantidade'] = len(sessao['exercicios'])
        return sessao


COR_PRINCIPAL = '#343C46'
COR_FUNDO = '#F4F4F4'
COR_CARTAO = '#FFFFFF'
COR_TEXTO = '#18212B'
COR_SECUNDARIA = '#59616B'
COR_BORDA = '#CBCED2'
TAM_TITULO = 24
TAM_BOTAO = 20
TAM_TEXTO = 18
TAM_CAMPO = 20
TAM_COMPLEMENTAR = 16
TAM_DIALOGO = 18
ALTURA_MINIMA = 56
TOQUE_MINIMO = 48
MARGEM = 16
ESPACO = 12
ESPACO_SECAO = 24
PREENCHIMENTO = 16


# A importação local permite testar a persistência sem depender do Flet.
def main(page):
    import flet as ft

    page.title = 'Facilita Treino'
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = COR_FUNDO
    page.padding = 0
    page.scroll = None

    def texto(valor, tamanho=TAM_TEXTO, cor=COR_TEXTO, destaque=False):
        return ft.Text(valor, size=tamanho, color=cor,
                       weight=ft.FontWeight.BOLD if destaque else None)

    def botao(rotulo, acao, icone=None, principal=True, expand=False):
        return ft.Button(
            content=ft.Text(rotulo, size=TAM_BOTAO,
                            color=COR_CARTAO if principal else COR_TEXTO),
            icon=icone,
            icon_color=COR_CARTAO if principal else COR_TEXTO,
            bgcolor=COR_PRINCIPAL if principal else COR_CARTAO,
            color=COR_CARTAO if principal else COR_TEXTO,
            height=ALTURA_MINIMA,
            expand=expand,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12)),
            on_click=acao,
        )

    def cartao(conteudo):
        return ft.Container(content=conteudo, bgcolor=COR_CARTAO,
                            border=ft.Border.all(1, COR_BORDA),
                            border_radius=12, padding=PREENCHIMENTO)

    def mensagem(titulo, detalhe, tipo='info'):
        icones = {'sucesso': (ft.Icons.CHECK_CIRCLE_OUTLINE, '#286447'),
                  'erro': (ft.Icons.ERROR_OUTLINE, '#A12B2B'),
                  'alerta': (ft.Icons.WARNING_AMBER_ROUNDED, '#946200'),
                  'info': (ft.Icons.INFO_OUTLINE, COR_PRINCIPAL)}
        icone, cor = icones[tipo]
        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row(controls=[ft.Icon(icone, color=cor, size=30),
                                    ft.Container(expand=True, content=texto(titulo, TAM_BOTAO, destaque=True))]),
            content=texto(detalhe, TAM_DIALOGO),
            actions=[botao('Entendi', lambda e: page.pop_dialog())],
        ))

    pilha = []
    area = ft.Column(expand=True, spacing=ESPACO, scroll=ft.ScrollMode.AUTO,
                     horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    rodape = ft.Row(spacing=ESPACO, visible=False)
    estrutura = ft.Column(expand=True, spacing=ESPACO,
                           controls=[area, rodape],
                           horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    page.add(ft.SafeArea(expand=True, content=ft.Container(
        expand=True, padding=MARGEM, content=estrutura)))

    secoes = {
        'treinos': ('Treinos', 'Criar e registrar treinos', ft.Icons.LIST_ALT),
        'exercicios': ('Exercícios', 'Consultar e cadastrar exercícios', ft.Icons.FITNESS_CENTER),
        'historico': ('Histórico', 'Consultar registros anteriores', ft.Icons.HISTORY),
    }

    def item_menu(destino):
        nome, descricao, icone = secoes[destino]
        return ft.Button(
            content=ft.Row(controls=[
                ft.Icon(icone, size=30, color=COR_CARTAO),
                ft.Column(expand=True, spacing=4, tight=True, controls=[
                    texto(nome, TAM_BOTAO, COR_CARTAO, True),
                    texto(descricao, TAM_COMPLEMENTAR, COR_CARTAO),
                ]),
            ], spacing=ESPACO),
            bgcolor=COR_PRINCIPAL, color=COR_CARTAO,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12),
                                 padding=PREENCHIMENTO),
            height=104,
            on_click=lambda e: abrir(destino),
        )

    def confirmar(titulo, detalhe, rotulo, acao, rotulo_cancelar="Cancelar"):
        def aceitar(e):
            page.pop_dialog()
            acao()
        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row(controls=[ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color='#946200', size=30),
                                   ft.Container(expand=True, content=texto(titulo, TAM_BOTAO, destaque=True))]),
            content=texto(detalhe, TAM_DIALOGO),
            actions=[ft.Column(tight=True, spacing=ESPACO,
                               horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                               controls=[botao(rotulo_cancelar, lambda e: page.pop_dialog(), principal=False),
                                         botao(rotulo, aceitar)])],
        ))

    def erro_operacao(erro):
        if isinstance(erro, (ErroCatalogo, ErroTreino)):
            mensagem('Não foi possível continuar', str(erro), 'erro')
        else:
            print(f'Erro na operação: {erro}')
            mensagem('Erro no banco de dados', 'Não foi possível concluir a operação. Tente novamente.', 'erro')

    def campo_texto(rotulo, valor='', **kwargs):
        return ft.TextField(label=rotulo, value=valor, text_size=TAM_CAMPO,
                            bgcolor=COR_CARTAO, height=ALTURA_MINIMA, **kwargs)

    def seletor_grupo(valor=None, todos=False, acao=None):
        opcoes = [ft.DropdownOption(key=str(i), text=n) for i, n in grupos_musculares(caminho)]
        if todos:
            opcoes.insert(0, ft.DropdownOption(key='todos', text='Todos os grupos'))
        return ft.Dropdown(label='Grupo muscular', value=valor, options=opcoes,
                           text_size=TAM_TEXTO, filled=True, fill_color=COR_CARTAO,
                           height=ALTURA_MINIMA, on_select=acao)

    def tela_catalogo(arquivado=False):
        lista = ft.Column(spacing=ESPACO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        busca = campo_texto('Pesquisar exercício', prefix_icon=ft.Icons.SEARCH)
        filtro = seletor_grupo('todos', todos=True)

        def atualizar(e=None):
            try:
                grupo = None if filtro.value in ('todos', None, '') else int(filtro.value)
                registros = consultar_exercicios(caminho, arquivado, busca.value or '', grupo)
                lista.controls = []
                for r in registros:
                    linha = cartao(ft.Row(controls=[
                        ft.Column(expand=True, spacing=4, tight=True, controls=[
                            texto(r['nome'], destaque=True), texto(r['grupo'], TAM_COMPLEMENTAR, COR_SECUNDARIA)]),
                        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=COR_PRINCIPAL),
                    ]))
                    linha.on_click = lambda e, i=r['id']: abrir('detalhes_exercicio', i)
                    lista.controls.append(linha)
                if not registros:
                    lista.controls = [cartao(texto('Nenhum exercício encontrado.' if (busca.value or filtro.value != 'todos') else 'Nenhum exercício arquivado.' if arquivado else 'Nenhum exercício cadastrado.'))]
                if e is not None:
                    page.update()
            except (sqlite3.Error, ErroCatalogo) as erro:
                erro_operacao(erro)

        busca.on_change = atualizar
        filtro.on_select = atualizar
        atualizar()
        controles = [texto('Exercícios arquivados' if arquivado else 'Exercícios', TAM_TITULO, destaque=True)]
        if not arquivado:
            controles.extend([botao('Novo exercício', lambda e: abrir('form_exercicio'), ft.Icons.ADD),
                              botao('Exercícios arquivados', lambda e: abrir('exercicios_arquivados'), ft.Icons.ARCHIVE, False)])
        controles.extend([busca, filtro, lista])
        return controles

    def restaurar(id_exercicio, do_cadastro=False):
        try:
            alterar_arquivamento(caminho, id_exercicio, False)
            if do_cadastro:
                voltar()
            else:
                renderizar()
            mensagem('Exercício restaurado', 'O exercício está novamente disponível no catálogo.', 'sucesso')
        except (sqlite3.Error, ErroCatalogo) as erro:
            erro_operacao(erro)

    def tela_form_exercicio(id_exercicio=None):
        registro = obter_exercicio(caminho, id_exercicio) if id_exercicio is not None else None
        nome = campo_texto('Nome do exercício', registro['nome'] if registro else '')
        grupo = seletor_grupo(str(registro['grupo_muscular_id']) if registro else None)

        def salvar(e):
            if salvar_btn.disabled:
                return
            salvar_btn.disabled = True
            page.update()
            try:
                salvar_exercicio(caminho, nome.value or '', int(grupo.value) if grupo.value else None, id_exercicio)
            except NomeDuplicado as erro:
                r = erro.registro
                if r['arquivado'] and id_exercicio is None:
                    confirmar('Exercício arquivado',
                              f'O exercício "{r["nome"]}" já existe no catálogo arquivado. Deseja restaurá-lo? O cadastro existente será preservado.',
                              'Restaurar exercício', lambda i=r['id']: restaurar(i, True))
                else:
                    mensagem('Nome já cadastrado', 'Já existe um exercício ativo ou arquivado com esse nome. Informe outro nome.', 'erro')
            except (sqlite3.Error, ErroCatalogo) as erro:
                erro_operacao(erro)
            else:
                voltar()
                mensagem('Exercício salvo', 'As informações foram salvas com sucesso.', 'sucesso')
            finally:
                salvar_btn.disabled = False
                if pilha[-1][0] == 'form_exercicio':
                    page.update()

        salvar_btn = botao('Salvar', salvar, ft.Icons.CHECK)
        return [texto('Editar exercício' if registro else 'Novo exercício', TAM_TITULO, destaque=True), nome, grupo, salvar_btn]

    def tela_detalhes_exercicio(id_exercicio):
        r = obter_exercicio(caminho, id_exercicio)
        situacao = 'Predefinido' if r['predefinido'] else 'Arquivado' if r['arquivado'] else 'Personalizado'
        controles = [texto('Detalhes do exercício', TAM_TITULO, destaque=True),
                     cartao(ft.Column(tight=True, spacing=ESPACO, controls=[texto(r['nome'], TAM_BOTAO, destaque=True),
                         texto(r['grupo']), texto(situacao, TAM_COMPLEMENTAR, COR_SECUNDARIA)])),
                     botao('Consultar histórico', lambda e: abrir('historico_exercicio', id_exercicio), ft.Icons.HISTORY)]
        def arquivar():
            try:
                alterar_arquivamento(caminho, id_exercicio, True)
                voltar()
                mensagem('Exercício arquivado', 'O histórico e os vínculos existentes foram preservados.', 'sucesso')
            except (sqlite3.Error, ErroCatalogo) as erro:
                erro_operacao(erro)
        if r['arquivado']:
            controles.append(botao('Restaurar exercício', lambda e: confirmar('Restaurar exercício?',
                'O exercício voltará ao catálogo ativo.', 'Restaurar exercício', lambda: restaurar(id_exercicio)), principal=False))
        elif not r['predefinido']:
            controles.extend([botao('Editar exercício', lambda e: abrir('form_exercicio', id_exercicio), principal=False),
                botao('Arquivar exercício', lambda e: confirmar('Arquivar exercício?',
                    'O exercício ficará indisponível para novos registros. O histórico será preservado.', 'Arquivar exercício', arquivar),
                    ft.Icons.ARCHIVE, False)])
        return controles

    def tela_treinos(arquivado=False):
        registros = consultar_modelos(caminho, arquivado)
        controles = [texto('Treinos arquivados' if arquivado else 'Meus treinos', TAM_TITULO, destaque=True)]
        if not arquivado:
            controles.extend([botao('Novo treino', lambda e: abrir_form_modelo(), ft.Icons.ADD),
                              botao('Treinos arquivados', lambda e: abrir('treinos_arquivados'), ft.Icons.ARCHIVE, False)])
        for r in registros:
            linha = cartao(ft.Row(controls=[ft.Column(expand=True, tight=True, spacing=4, controls=[
                texto(r['nome'], destaque=True), texto(f"{r['quantidade']} exercícios cadastrados", TAM_COMPLEMENTAR, COR_SECUNDARIA)]),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=COR_PRINCIPAL)]))
            linha.on_click = lambda e, i=r['id']: abrir('detalhes_modelo', i)
            controles.append(linha)
        if not registros:
            controles.append(cartao(texto('Nenhum treino arquivado.' if arquivado else 'Nenhum treino cadastrado.')))
        return controles

    def abrir_form_modelo(modelo_id=None):
        modelo = obter_modelo(caminho, modelo_id) if modelo_id is not None else {'nome': '', 'exercicios': []}
        itens = modelo['exercicios']
        rascunho = {'id': modelo_id, 'nome': modelo['nome'], 'itens': itens,
                    'proxima_ordem': max((i['ordem'] for i in itens), default=0) + 1}
        abrir('form_modelo', rascunho)

    def campos_modelo(item):
        campos = []
        for chave, rotulo in [('series', 'Séries'), ('repeticoes', 'Reps.'), ('carga', 'Carga (kg)')]:
            valor = item.get(chave)
            campo = campo_texto(rotulo, '' if valor is None else str(valor),
                                keyboard_type=ft.KeyboardType.NUMBER, expand=True)
            campo.on_change = lambda e, c=chave, f=campo: item.__setitem__(c, f.value or '')
            campos.append(campo)
        return ft.Row(controls=campos, spacing=8)

    def tela_form_modelo(rascunho):
        nome = campo_texto('Nome do treino', rascunho['nome'])
        nome.on_change = lambda e: rascunho.__setitem__('nome', nome.value or '')
        lista = ft.Column(spacing=ESPACO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        def remover(item):
            rascunho['itens'].remove(item)
            atualizar_lista()
            page.update()
        def atualizar_lista():
            lista.controls = []
            for item in rascunho['itens']:
                conteudo = [texto(item['nome'], destaque=True), texto(item['grupo'], TAM_COMPLEMENTAR, COR_SECUNDARIA)]
                if item['arquivado']:
                    conteudo.append(texto('Arquivado: indisponível para novas sessões.', TAM_COMPLEMENTAR, COR_SECUNDARIA))
                conteudo.extend([campos_modelo(item), botao('Remover exercício', lambda e, i=item: remover(i), principal=False)])
                lista.controls.append(cartao(ft.Column(controls=conteudo, spacing=ESPACO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)))
            if not lista.controls:
                lista.controls.append(cartao(texto('Nenhum exercício adicionado.')))
        atualizar_lista()
        def salvar(e):
            if salvar_btn.disabled:
                return
            salvar_btn.disabled = True
            page.update()
            try:
                salvar_modelo(caminho, nome.value or '', rascunho['itens'], rascunho['id'])
            except (sqlite3.Error, ErroTreino) as erro:
                erro_operacao(erro)
            else:
                voltar()
                mensagem('Treino salvo', 'O modelo de treino foi salvo com sucesso.', 'sucesso')
            finally:
                salvar_btn.disabled = False
                if pilha[-1][0] == 'form_modelo':
                    page.update()
        salvar_btn = botao('Salvar treino', salvar, ft.Icons.CHECK)
        return [texto('Editar treino' if rascunho['id'] is not None else 'Novo treino', TAM_TITULO, destaque=True),
                nome, texto('Exercícios', TAM_BOTAO, destaque=True), lista,
                botao('Adicionar exercício', lambda e: abrir('selecionar_exercicio_modelo', rascunho), ft.Icons.ADD, False), salvar_btn]

    def tela_selecao_modelo(rascunho, em_sessao=False):
        lista = ft.Column(spacing=ESPACO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        busca = campo_texto('Pesquisar exercício', prefix_icon=ft.Icons.SEARCH)
        filtro = seletor_grupo('todos', todos=True)
        def adicionar(r):
            if any(i['exercicio_id'] == r['id'] for i in rascunho['itens']):
                mensagem('Exercício já adicionado', 'O exercício já pertence a este treino.', 'erro')
                return
            rascunho['itens'].append({'exercicio_id': r['id'], 'nome': r['nome'], 'grupo': r['grupo'],
                                     'arquivado': r['arquivado'], 'ordem': rascunho['proxima_ordem'],
                                     'series': None, 'repeticoes': None, 'carga': None})
            rascunho['proxima_ordem'] += 1
            voltar()
        def atualizar(e=None):
            try:
                grupo = None if filtro.value in ('todos', None, '') else int(filtro.value)
                ids = {i['exercicio_id'] for i in rascunho['itens']}
                registros = [r for r in consultar_exercicios(caminho, False, busca.value or '', grupo) if r['id'] not in ids]
                lista.controls = []
                for r in registros:
                    linha = cartao(ft.Row(controls=[ft.Column(expand=True, tight=True, spacing=4, controls=[
                        texto(r['nome'], destaque=True), texto(r['grupo'], TAM_COMPLEMENTAR, COR_SECUNDARIA)]),
                        ft.Icon(ft.Icons.ADD, color=COR_PRINCIPAL)]))
                    linha.on_click = lambda e, reg=r: adicionar(reg)
                    lista.controls.append(linha)
                if not registros:
                    lista.controls = [cartao(texto('Nenhum exercício disponível para adicionar.'))]
                if e is not None:
                    page.update()
            except (sqlite3.Error, ErroCatalogo) as erro:
                erro_operacao(erro)
        busca.on_change = atualizar
        filtro.on_select = atualizar
        atualizar()
        return [texto('Selecionar exercício', TAM_TITULO, destaque=True),
                *([botao('Novo exercício', lambda e: abrir('form_exercicio'), ft.Icons.ADD)] if em_sessao else []),
                busca, filtro, lista]

    def restaurar_modelo(id_modelo, novo_nome=None):
        try:
            alterar_arquivamento_modelo(caminho, id_modelo, False, novo_nome)
        except NomeTreinoDuplicado as erro:
            if pilha[-1][0] == 'renomear_restauracao':
                erro_operacao(erro)
            else:
                abrir('renomear_restauracao', id_modelo)
                mensagem('Nome em uso', 'Já existe um treino ativo com esse nome. Informe outro nome para restaurar.', 'alerta')
        except (sqlite3.Error, ErroTreino) as erro:
            erro_operacao(erro)
        else:
            if pilha[-1][0] == 'renomear_restauracao':
                pilha.pop()
            voltar()
            mensagem('Treino restaurado', 'O modelo está novamente disponível. Os vínculos e o histórico foram preservados.', 'sucesso')

    def tela_renomear_restauracao(id_modelo):
        r = obter_modelo(caminho, id_modelo)
        nome = campo_texto('Novo nome do treino', r['nome'])
        def salvar(e):
            if btn.disabled:
                return
            btn.disabled = True
            page.update()
            try:
                restaurar_modelo(id_modelo, nome.value or '')
            finally:
                btn.disabled = False
                if pilha[-1][0] == 'renomear_restauracao':
                    page.update()
        btn = botao('Restaurar treino', salvar, ft.Icons.CHECK)
        return [texto('Restaurar treino', TAM_TITULO, destaque=True),
                texto('Escolha um nome que não esteja em uso por outro treino ativo.'), nome, btn,
                botao('Cancelar', lambda e: voltar(), principal=False)]

    def tela_detalhes_modelo(id_modelo):
        r = obter_modelo(caminho, id_modelo)
        itens = r['exercicios']
        ativos = [i for i in itens if not i['arquivado']]
        controles = [texto(r['nome'], TAM_TITULO, destaque=True),
                     texto(f'{len(itens)} exercícios cadastrados', TAM_COMPLEMENTAR, COR_SECUNDARIA)]
        def iniciar(e):
            if not ativos:
                mensagem('Treino indisponível', 'Este treino não possui exercícios ativos. Edite o modelo ou restaure um exercício para continuar.', 'alerta')
            else:
                try:
                    abrir('sessao', preparar_sessao(caminho, id_modelo))
                except (sqlite3.Error, ErroTreino) as erro:
                    erro_operacao(erro)
        def arquivar():
            try:
                alterar_arquivamento_modelo(caminho, id_modelo, True)
                voltar()
                mensagem('Treino arquivado', 'Os exercícios associados e o histórico foram preservados.', 'sucesso')
            except (sqlite3.Error, ErroTreino) as erro:
                erro_operacao(erro)
        if r['arquivado']:
            controles.append(texto('Treino arquivado', TAM_COMPLEMENTAR, COR_SECUNDARIA))
            controles.append(botao('Restaurar treino', lambda e: confirmar('Restaurar treino?', 'O modelo voltará à lista de treinos ativos se o nome estiver disponível.', 'Restaurar treino', lambda: restaurar_modelo(id_modelo))))
        else:
            controles.extend([botao('Iniciar treino', iniciar, ft.Icons.PLAY_ARROW),
                              botao('Editar treino', lambda e: abrir_form_modelo(id_modelo), principal=False),
                              botao('Arquivar treino', lambda e: confirmar('Arquivar treino?', 'O treino ficará indisponível para novas sessões. O histórico será preservado.', 'Arquivar treino', arquivar), ft.Icons.ARCHIVE, False)])
        controles.append(texto('Exercícios', TAM_BOTAO, destaque=True))
        for i in itens:
            controles.append(cartao(ft.Column(tight=True, spacing=4, controls=[texto(i['nome'], destaque=True),
                texto(i['grupo'] + (' | Arquivado' if i['arquivado'] else ''), TAM_COMPLEMENTAR, COR_SECUNDARIA)])))
        return controles

    def tabela_historico(cabecalhos, registros, pesos=(1, 1, 1, 1), alinhar_nome=False):
        def linha(valores, cabecalho=False):
            return ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ft.Container(expand=peso, content=ft.Text(
                    str(v), size=TAM_COMPLEMENTAR if cabecalho else TAM_TEXTO,
                    color=COR_TEXTO,
                    text_align=ft.TextAlign.LEFT if alinhar_nome and pos == 0 else ft.TextAlign.CENTER,
                    weight=ft.FontWeight.BOLD if cabecalho else None))
                    for pos, (v, peso) in enumerate(zip(valores, pesos))])
        controles = [linha(cabecalhos, True)]
        for registro in registros:
            controles.extend([ft.Divider(color=COR_BORDA), linha(registro)])
        return ft.Column(spacing=8, controls=controles)

    def tabela_historico_exercicio(id_exercicio):
        registros = consultar_historico_exercicio(caminho, id_exercicio)
        if not registros:
            return texto('Nenhum registro anterior.', TAM_COMPLEMENTAR, COR_SECUNDARIA)
        return tabela_historico(('Sessão', 'Séries', 'Reps.', 'kg'),
            [(r['sessao_id'], r['series'], r['repeticoes'], r['carga']) for r in registros])

    def tela_historico_geral():
        controles = [texto('Histórico', TAM_TITULO, destaque=True)]
        registros = consultar_historico_geral(caminho)
        if not registros:
            controles.append(cartao(texto('Nenhuma sessão registrada.')))
        for r in registros:
            quantidade = r['quantidade']
            descricao = '1 exercício registrado' if quantidade == 1 else f'{quantidade} exercícios registrados'
            linha = cartao(ft.Row(controls=[ft.Column(expand=True, tight=True, spacing=4, controls=[
                texto(r['nome'], TAM_BOTAO, destaque=True),
                texto(f"Sessão nº {r['id']}"), texto(descricao, TAM_COMPLEMENTAR, COR_SECUNDARIA)]),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color=COR_PRINCIPAL)]))
            linha.on_click = lambda e, i=r['id']: abrir('detalhes_sessao', i)
            controles.append(linha)
        return controles

    def tela_detalhes_sessao(id_sessao):
        r = obter_sessao(caminho, id_sessao)
        quantidade = r['quantidade']
        descricao = '1 exercício registrado' if quantidade == 1 else f'{quantidade} exercícios registrados'
        resumo = cartao(ft.Column(tight=True, spacing=4, controls=[
            texto(r['nome'], TAM_BOTAO, destaque=True), texto(f"Sessão nº {r['id']}"),
            texto(descricao, TAM_COMPLEMENTAR, COR_SECUNDARIA)]))
        linhas = [(i['nome'], i['series'], i['repeticoes'], i['carga']) for i in r['exercicios']]
        tabela = tabela_historico(('Exercício', 'Séries', 'Reps.', 'kg'), linhas,
                                   pesos=(2, 1, 1, 1), alinhar_nome=True)
        return [texto('Detalhes da sessão', TAM_TITULO, destaque=True), resumo, cartao(tabela)]

    def tela_historico_individual(id_exercicio):
        r = obter_exercicio(caminho, id_exercicio)
        return [texto('Histórico individual', TAM_TITULO, destaque=True),
                texto(r['nome'], TAM_BOTAO, destaque=True),
                cartao(tabela_historico_exercicio(id_exercicio))]

    # O rascunho permanece em memória; somente o salvamento explícito persiste a sessão.
    def tela_sessao(rascunho):
        def cartao_sessao(item):
            id_exercicio = item['exercicio_id']
            expandido = id_exercicio in rascunho['expandidos']
            painel = ft.Column(spacing=8, visible=expandido,
                controls=[tabela_historico_exercicio(id_exercicio)] if expandido else [])
            def alternar(e):
                try:
                    if painel.visible:
                        painel.visible = False
                        rascunho['expandidos'].discard(id_exercicio)
                        historico.content.value = 'Consultar histórico'
                    else:
                        painel.controls = [tabela_historico_exercicio(id_exercicio)]
                        painel.visible = True
                        rascunho['expandidos'].add(id_exercicio)
                        historico.content.value = 'Recolher histórico'
                    page.update()
                except sqlite3.Error as erro:
                    erro_operacao(erro)
            historico = botao('Recolher histórico' if expandido else 'Consultar histórico',
                              alternar, ft.Icons.HISTORY, False)
            return cartao(ft.Column(spacing=ESPACO, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                controls=[texto(item['nome'], destaque=True), campos_modelo(item), historico, painel]))

        def salvar(e):
            if rascunho['salvando'] or rascunho['concluida']:
                return
            rascunho['salvando'] = True
            salvar_btn.disabled = True
            adicionar_btn.disabled = True
            cancelar_btn.disabled = True
            page.update()
            try:
                sessao_id = salvar_sessao(caminho, rascunho['id'], rascunho['itens'])
            except (sqlite3.Error, ErroTreino) as erro:
                erro_operacao(erro)
            else:
                rascunho['concluida'] = True
                voltar_sem_confirmar()
                mensagem('Sessão salva!', f'Sessão nº {sessao_id} registrada com sucesso.', 'sucesso')
            finally:
                rascunho['salvando'] = False
                if not rascunho['concluida']:
                    salvar_btn.disabled = adicionar_btn.disabled = cancelar_btn.disabled = False
                    page.update()

        salvar_btn = botao('Salvar sessão', salvar, ft.Icons.CHECK)
        adicionar_btn = botao('Adicionar exercício', lambda e: abrir('selecionar_exercicio_sessao', rascunho)
                              if not rascunho['salvando'] and not rascunho['concluida'] else None, ft.Icons.ADD, False)
        cancelar_btn = botao('Cancelar sessão', lambda e: voltar(), principal=False)
        return [texto(rascunho['nome'], TAM_TITULO, destaque=True),
                *[cartao_sessao(i) for i in rascunho['itens']], adicionar_btn, salvar_btn, cancelar_btn]

    def renderizar():
        tela, parametro = pilha[-1]
        if tela == 'inicio':
            area.controls = [
                ft.Column(controls=[ft.Icon(ft.Icons.FITNESS_CENTER, size=52, color=COR_PRINCIPAL),
                                    texto('Facilita Treino', TAM_TITULO, destaque=True)],
                          spacing=ESPACO,
                          horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ft.Container(height=ESPACO_SECAO),
                *[item_menu(destino) for destino in secoes],
            ]
            rodape.visible = False
        else:
            try:
                if tela == 'treinos':
                    area.controls = tela_treinos()
                elif tela == 'treinos_arquivados':
                    area.controls = tela_treinos(True)
                elif tela == 'detalhes_modelo':
                    area.controls = tela_detalhes_modelo(parametro)
                elif tela == 'form_modelo':
                    area.controls = tela_form_modelo(parametro)
                elif tela == 'selecionar_exercicio_modelo':
                    area.controls = tela_selecao_modelo(parametro)
                elif tela == 'renomear_restauracao':
                    area.controls = tela_renomear_restauracao(parametro)
                elif tela == 'sessao':
                    area.controls = tela_sessao(parametro)
                elif tela == 'selecionar_exercicio_sessao':
                    area.controls = tela_selecao_modelo(parametro, em_sessao=True)
                elif tela == 'exercicios':
                    area.controls = tela_catalogo()
                elif tela == 'exercicios_arquivados':
                    area.controls = tela_catalogo(True)
                elif tela == 'form_exercicio':
                    area.controls = tela_form_exercicio(parametro)
                elif tela == 'detalhes_exercicio':
                    area.controls = tela_detalhes_exercicio(parametro)
                elif tela == 'historico':
                    area.controls = tela_historico_geral()
                elif tela == 'detalhes_sessao':
                    area.controls = tela_detalhes_sessao(parametro)
                elif tela == 'historico_exercicio':
                    area.controls = tela_historico_individual(parametro)
                else:
                    raise ErroTreino('Tela não encontrada.')
            except (sqlite3.Error, ErroCatalogo, ErroTreino) as erro:
                area.controls = [texto('Não foi possível carregar a tela.')]
                erro_operacao(erro)
            rodape.controls = [botao('Voltar', lambda e: voltar(), ft.Icons.ARROW_BACK, False, True),
                               botao('Início', lambda e: inicio(), ft.Icons.HOME, False, True)]
            rodape.visible = True
        if page.views and hasattr(page.views[0], 'can_pop'):
            page.views[0].can_pop = len(pilha) == 1
        page.update()

    def abrir(tela, parametro=None):
        pilha.append((tela, parametro))
        renderizar()

    def sessao_em_andamento():
        return next((p for t, p in pilha if t == 'sessao' and not p['concluida']), None)

    def voltar_sem_confirmar():
        if len(pilha) > 1:
            pilha.pop()
            renderizar()

    def confirmar_descarte(acao):
        confirmar('Cancelar sessão?', 'Os dados não salvos serão descartados. Exercícios já cadastrados no catálogo serão mantidos.',
                  'Descartar sessão', acao, 'Continuar sessão')

    def voltar():
        rascunho = sessao_em_andamento()
        if rascunho and rascunho['salvando']:
            return
        if pilha and pilha[-1][0] == 'sessao' and rascunho:
            confirmar_descarte(voltar_sem_confirmar)
        else:
            voltar_sem_confirmar()

    def inicio_sem_confirmar():
        pilha[:] = [('inicio', None)]
        renderizar()

    def inicio():
        rascunho = sessao_em_andamento()
        if rascunho:
            if not rascunho['salvando']:
                confirmar_descarte(inicio_sem_confirmar)
        else:
            inicio_sem_confirmar()

    # Impede a remoção automática da tela para aplicar o fluxo de confirmação.
    async def retorno_nativo(e):
        await e.control.confirm_pop(False)
        voltar()

    if page.views and hasattr(page.views[0], 'on_confirm_pop'):
        page.views[0].on_confirm_pop = retorno_nativo

    try:
        caminho = caminho_banco()
        inicializar_banco(caminho)
        contagens, valido = verificar_banco(caminho)
        if not valido:
            raise RuntimeError('A verificação de integridade não foi aprovada.')
        print(f'Banco: {caminho}\nContagens: {contagens}\nIntegridade: OK')
    except (OSError, sqlite3.Error, RuntimeError) as erro:
        print(f'Erro ao inicializar: {erro}')
        area.controls = [texto('Facilita Treino', TAM_TITULO, destaque=True)]
        page.update()
        mensagem('Erro no banco de dados', 'Não foi possível abrir o banco. Nenhum dado será apagado automaticamente. Consulte o terminal.', 'erro')
        return
    inicio()


if __name__ == '__main__':
    import flet as ft
    ft.run(main)
