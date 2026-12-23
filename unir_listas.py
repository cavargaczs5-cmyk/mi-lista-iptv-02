import re
import urllib.request
import ssl
import concurrent.futures
from urllib.parse import urlparse

URLS = [
    "https://raw.githubusercontent.com/JMigue85/IPTV-SV/refs/heads/main/IPTVSV.m3u",
    "https://iptv-org.github.io/iptv/languages/spa.m3u",
    "https://www.tdtchannels.com/lists/tv.m3u8",
    "https://www.m3u.cl/lista/total.m3u",
    "https://tecnotv.club/z7vd/listamaster.m3u",
    "https://tecnotv.club/z7vd/listadeportiva.m3u",
    "https://srregio.online/php/regiotv.m3u?usuario=regio36&clave=regio36"
]

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
}

# Prioridad 1: Marcas, Empresas y Plataformas (Solo canales que pertenecen a la marca)
MARCAS = [
    ("Pluto TV", r"\bpluto\b|plu-"),
    ("Free TV", r"\bfree\s*tv\b|freetv"),
    ("Runtime", r"\bruntime\b"),
    ("Canela TV", r"\bcanela\b"),
    ("RTVE", r"\brtve\b|\bla\s*1\b|\bla\s*2\b|\b24h\b|\bteledeporte\b|\bclan\b|\bstar\s*tve\b"),
    ("Atresmedia", r"\bantena\s*3\b|\bla\s*sexta\b|\bneox\b|\bnova\b|\bmega\b.*es|\batres"),
    ("Mediaset", r"\btelecinco\b|\bcuatro\b|\bfdf\b|\bboing\b|\benergy\b|\bdivinity\b|\bbe\s*mad\b"),
    ("3Cat", r"\b3cat\b|\btv3\b|\besport3\b|\bsx3\b|\b324\b"),
    ("HBO", r"\bhbo\b"),
    ("ESPN", r"\bespn\b"),
    ("Fox Sports", r"\bfox\s*sports\b|\bfox\s*deportes\b"),
    ("DIRECTV Sports", r"\bdsports\b|\bdirectv\s*sports\b"),
    ("beIN Sports", r"\bbein\b"),
    ("Claro Sports", r"\bclaro\s*sports\b|\bclaro\s*cinema\b|\bclaro\s*musica\b"),
    ("Movistar", r"\bmovistar\b"),
    ("Universal", r"\buniversal\b|\bsysfy\b|\bstudio\s*universal\b|\bcalle\s*13\b"),
    ("Warner Bros Discovery", r"\bwarner\b|\btnt\b|\bspace\b|\bcartoon\s*network\b|\bcartoonito\b|\btooncast\b|\bdiscovery\b|\banimal\s*planet\b|\bhistory\b|\bhgtv\b|\bfood\s*network\b|\btlc\b|\bid\b|\bcnn\b"),
    ("Disney", r"\bdisney\b|\bstar\s*channel\b|\bfx\b|\bnat\s*geo\b|\bnational\s*geographic\b|\bespn\b"),
    ("Paramount", r"\bparamount\b|\bmtv\b|\bnick\b|\bnickelodeon\b|\bcomedy\s*central\b|\btelefe\b|\bchilevision\b"),
    ("Sony", r"\bsony\b|\baxn\b"),
    ("AMC Networks", r"\bamc\b|\bel\s*gourmet\b|\bfilm\s*&?\s*arts\b|\beuropa\s*europa\b|\bmas\s*chic\b"),
    ("TelevisaUnivision", r"\blas\s*estrellas\b|\bunivision\b|\bunimas\b|\bgalavision\b|\btudn\b|\bdistrito\s*comedia\b|\btlnovelas\b|\bbandamax\b|\bunicable\b|\bgolden\b|\bde\s*pelicula\b|\bbitme\b"),
    ("TV Azteca", r"\bazteca\b|\badn\s*40\b|\bclic\b|\bcorazon\b|\bcinema\b.*az"),
    ("Telemundo", r"\btelemundo\b"),
    ("Multimedios", r"\bmultimedios\b|\bmilenio\b|\bteleritmo\b"),
    ("Stingray", r"\bstingray\b"),
    ("EnerGeek", r"\benergeek\b"),
    ("ENT Media", r"\bent\s*(channel|family|drama|classic|life|movies|comedy)\b|\btotal\s*music\b"),
]

# Prioridad 2: Países y detección por dominio/código/región
PAISES_MAP = {
    "Ecuador": [r"\becuador\b", r"\.ec\b", r"ecuavisa", r"teleamazonas", r"tc\s*television", r"rts\b", r"tvc\b", r"oromar", r"gamavision", r"telerama", r"manavision", r"zaracay", r"ecotel", r"majestad", r"asomavision", r"canalsur.*ec", r"guayaquil", r"quito", r"cuenca", r"manabi", r"loja", r"ambato", r"riobamba", r"machala", r"esmeraldas", r"cotopaxi", r"chimborazo", r"azuay", r"guayas", r"pichincha"],
    "México": [r"\bmexico\b", r"\bméxico\b", r"\.mx\b", r"cdmx", r"monterrey", r"guadalajara", r"jalisco", r"yucatan", r"chiapas", r"puebla", r"sonora", r"chihuahua", r"tijuana", r"mexiquense", r"canal\s*once", r"imagen\s*tv", r"canal\s*5\b.*mx", r"canal\s*22\b"],
    "Colombia": [r"\bcolombia\b", r"\.co\b", r"caracol", r"rcn\b", r"senal\s*colombia", r"teleantioquia", r"telecaribe", r"telepacifico", r"telecafe", r"telemedellin", r"canal\s*capital", r"citytv", r"win\s*sports", r"bogota", r"medellin", r"cali\b", r"barranquilla", r"santander"],
    "Perú": [r"\bperu\b", r"\bperú\b", r"\.pe\b", r"latina\b", r"america\s*tv.*pe", r"panamericana", r"atv\b", r"willax", r"exitosa", r"tv\s*peru", r"canal\s*n\b", r"liga\s*1", r"lima\b", r"arequipa", r"cusco", r"huancayo", r"trujillo", r"iquitos"],
    "Chile": [r"\bchile\b", r"\.cl\b", r"mega\b", r"chilevision", r"tvn\b", r"canal\s*13.*cl", r"la\s*red\b", r"bio\s*bio", r"ucv\b", r"t13", r"santiago\b", r"valparaiso", r"concepcion", r"antofagasta", r"temuco", r"aysen", r"chiloe"],
    "Argentina": [r"\bargentina\b", r"\.ar\b", r"telefe", r"el\s*trece", r"eltrece", r"america\s*tv.*ar", r"el\s*nueve", r"elnueve", r"c5n", r"tn\b", r"tyc\s*sports", r"a24\b", r"cronica", r"canal\s*26.*ar", r"buenos\s*aires", r"cordoba.*ar", r"rosario", r"mendoza", r"misiones", r"jujuy", r"salta", r"neuquen", r"chubut", r"santa\s*fe"],
    "España": [r"\bespana\b", r"\bespaña\b", r"\bspain\b", r"\.es\b", r"andalucia", r"catalunya", r"cataluña", r"madrid", r"canarias", r"galicia", r"extremadura", r"castilla", r"cantabria", r"valencia", r"sevilla", r"malaga", r"granada", r"cadiz", r"cordoba.*es", r"alicante", r"murcia", r"etb", r"telemadrid", r"canal\s*sur"],
    "El Salvador": [r"\bel\s*salvador\b", r"\.sv\b", r"tcs\b", r"megavision", r"tves", r"tvo\b", r"canal\s*12.*sv", r"canal\s*19.*sv", r"canal\s*21.*sv"],
    "Guatemala": [r"\bguatemala\b", r"\.gt\b", r"guatevision", r"televisiete", r"teleonce", r"trecevision", r"tn23", r"azteca\s*guate", r"canal\s*antigua", r"quetzaltenango", r"escuintla"],
    "Honduras": [r"\bhonduras\b", r"\.hn\b", r"hch\b", r"televicentro", r"tsi\b", r"canal\s*5\s*el\s*lider", r"telecadena", r"teleceiba", r"tegucigalpa", r"san\s*pedro\s*sula", r"choluteca"],
    "Costa Rica": [r"\bcosta\s*rica\b", r"\.cr\b", r"teletica", r"repretel", r"td\+", r"futv", r"multimedios.*cr", r"san\s*jose.*cr", r"alajuela", r"guanacaste", r"puntarenas"],
    "Paraguay": [r"\bparaguay\b", r"\.py\b", r"telefuturo", r"snt\b", r"trece.*py", r"latele", r"npy", r"c9n", r"abc\s*tv", r"unicanal", r"asuncion"],
    "República Dominicana": [r"\brepublica\s*dominicana\b", r"\bdominicana\b", r"\.do\b", r"telemicro", r"color\s*vision", r"cdn\b", r"antena\s*7", r"telesistema", r"digital\s*15", r"santo\s*domingo"],
    "Venezuela": [r"\bvenezuela\b", r"\.ve\b", r"venevision", r"globovision", r"televen", r"vtv\b.*ve", r"tves.*ve", r"telesur", r"zulia", r"tachira"],
    "Bolivia": [r"\bbolivia\b", r"\.bo\b", r"unitel", r"red\s*uno", r"bolivision", r"atb\b", r"pat\b", r"cadena\s*a", r"la\s*paz", r"santa\s*cruz.*bo", r"cochabamba"],
    "Uruguay": [r"\buruguay\b", r"\.uy\b", r"canal\s*4.*uy", r"canal\s*10.*uy", r"teledoce", r"vtv.*uy", r"montevideo"],
    "Nicaragua": [r"\bnicaragua\b", r"\.ni\b", r"canal\s*10.*ni", r"canal\s*6.*ni", r"tn8", r"vostv", r"managua"],
    "Panamá": [r"\bpanama\b", r"\bpanamá\b", r"\.pa\b", r"tvn.*pa", r"telemetro", r"rpc\b", r"nex\b", r"sertv"],
    "Estados Unidos": [r"\busa\b", r"\bunited\s*states\b", r"\.us\b", r"florida", r"texas", r"california", r"new\s*york", r"miami", r"dallas", r"houston", r"los\s*angeles"],
    "Puerto Rico": [r"\bpuerto\s*rico\b", r"\.pr\b", r"wapa", r"telemundo\s*pr", r"teleonce.*pr"],
    "Cuba": [r"\bcuba\b", r"\.cu\b", r"cubavision", r"telerebelde", r"canal\s*caribe"],
}

# Prioridad 3: Fusión de temáticas similares (Evita duplicados idiomáticos y elimina UNDEFINED)
TEMATICAS_MAP = [
    ("Deportes", r"sport|deport|futbol|fútbol|golf|mma|ufc|box|poker|liga|racing|motor|velocidad|padel"),
    ("Cine y Películas", r"movie|cine|pelicula|película|film|accion|acción|terror|western|drama|suspenso|romance"),
    ("Series y Novelas", r"serie|novela|telenovela|sitcom|pasiones|dorama|coreano"),
    ("Noticias", r"news|noticia|informativo|24\s*horas|24h|actualidad|alerta|congreso|parlamento|senado|legislative"),
    ("Infantil y Animación", r"kid|infantil|cartoon|animacion|animación|anime|junior|jr|toons|bob\s*esponja|naruto|pokemon|pitufos"),
    ("Música", r"music|música|musical|radio|fm\b|hits|pop|rock|cumbia|salsa|metal|dance|retro|vevo|concert"),
    ("Documentales y Cultura", r"docu|cultura|culture|historia|history|ciencia|science|naturaleza|nature|viajes|travel|educa|investigacion|investigación|misterio|crimen|forense"),
    ("Religioso", r"religio|dios|cristo|iglesia|fe\b|gospel|bethel|enlace|ewtn|3abn|esperanza|avivamiento|catolic"),
    ("Entretenimiento y Variedades", r"entertain|entretenimiento|reality|comedia|comedy|humor|estilo\s*de\s*vida|lifestyle|cocina|cooking|moda|familia|family|varios"),
]
def limpiar_nombre(nombre):
    # Elimina etiquetas técnicas de calidad, país entre paréntesis, opciones y basura
    n = re.sub(r'\[.*?\]', '', nombre)
    n = re.sub(r'\((1080p|720p|576p|540p|480p|360p|240p|SD|HD|FHD|UHD|4K|Nacional|Local|GEO.*?|Not 24/7|No 24/7|Inestable|Opc.*?\d*|v\d+|V\d+)\)', '', n, flags=re.IGNORECASE)
    n = re.sub(r'\b(SD|HD|FHD|UHD|4K|H3|H3S|OPC\.?\s*\d+|OP\s*\d+|V\d+)\b', '', n, flags=re.IGNORECASE)
    n = re.sub(r'\s+', ' ', n).strip(' -|:')
    return n if n else nombre.strip()

def detectar_grupo(nombre, tvg_id, group_orig, url):
    texto_busqueda = f"{nombre} {tvg_id} {group_orig}".lower()
    
    # 1. Prioridad Ecuador (Siempre primero y exacto)
    for pat in PAISES_MAP["Ecuador"]:
        if re.search(pat, texto_busqueda, re.IGNORECASE):
            return "Ecuador"

    # 2. Prioridad Marca / Empresa / Plataforma
    for marca, pat in MARCAS:
        if re.search(pat, texto_busqueda, re.IGNORECASE):
            return marca

    # 3. Prioridad País (Incluyendo regionales)
    for pais, patrones in PAISES_MAP.items():
        if pais == "Ecuador":
            continue
        for pat in patrones:
            if re.search(pat, texto_busqueda, re.IGNORECASE):
                return pais

    # 4. Prioridad Temática Unificada (Resuelve UNDEFINED y grupos dispersos)
    for tema, pat in TEMATICAS_MAP:
        if re.search(pat, texto_busqueda, re.IGNORECASE):
            return tema

    return "General"

def descargar_lista(url):
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=25, context=CTX) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        print(f"Error descargando {url}: {e}")
        return ""

def probar_stream(canal):
    url = canal["url"]
    # Plataformas web o streams conocidos se conservan si responden rápido
    if any(x in url.lower() for x in ["youtube.com", "twitch.tv", "dailymotion.com", "kick.com", "pluto.tv", "jmp2.uk", "amagi.tv", "otteravision"]):
        canal["latencia"] = 0.5
        return canal
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        import time
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=5, context=CTX) as resp:
            chunk = resp.read(2048)
            latencia = time.time() - t0
            if resp.status in (200, 206, 301, 302) and len(chunk) > 0:
                canal["latencia"] = latencia
                return canal
    except Exception:
        pass
    return None

def parsear_m3u(contenido):
    canales = []
    lineas = contenido.splitlines()
    meta_actual = None
    extras = []
    
    for linea in lineas:
        linea = linea.strip()
        if not linea or linea.startswith("#EXTM3U"):
            continue
        if linea.startswith("#EXTINF:"):
            meta_actual = linea
            extras = []
        elif linea.startswith("#"):
            if meta_actual:
                extras.append(linea)
        else:
            if meta_actual and (linea.startswith("http://") or linea.startswith("https://")):
                tvg_id = re.search(r'tvg-id="([^"]*)"', meta_actual)
                tvg_logo = re.search(r'tvg-logo="([^"]*)"', meta_actual)
                group_title = re.search(r'group-title="([^"]*)"', meta_actual)
                
                partes = meta_actual.split(",", 1)
                nombre_raw = partes[1].strip() if len(partes) > 1 else "Canal"
                
                canales.append({
                    "nombre_raw": nombre_raw,
                    "nombre": limpiar_nombre(nombre_raw),
                    "tvg_id": tvg_id.group(1) if tvg_id else "",
                    "logo": tvg_logo.group(1) if tvg_logo else "",
                    "grupo_orig": group_title.group(1) if group_title else "",
                    "extras": extras,
                    "url": linea,
                    "latencia": 99.0
                })
            meta_actual = None
            extras = []
    return canales

def main():
    todos = []
    urls_vistas = set()
    logos_oficiales = {}

    for u in URLS:
        texto = descargar_lista(u)
        parseados = parsear_m3u(texto)
        for c in parseados:
            if c["url"] in urls_vistas:
                continue
            urls_vistas.add(c["url"])
            clave_nombre = re.sub(r'[^a-z0-9]', '', c["nombre"].lower())
            # Guardar el mejor logo oficial disponible
            if clave_nombre and c["logo"] and c["logo"].startswith("http"):
                if clave_nombre not in logos_oficiales or "imgur" in c["logo"] or "wikimedia" in c["logo"]:
                    logos_oficiales[clave_nombre] = c["logo"]
            todos.append(c)

    print(f"Canales únicos por URL: {len(todos)}. Verificando estabilidad de señales...")

    # Verificar señales activas en paralelo para descartar caídas o lentas
    activos = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=40) as executor:
        resultados = executor.map(probar_stream, todos)
        for r in resultados:
            if r is not None:
                activos.append(r)

    print(f"Canales activos y estables: {len(activos)}")

    # Deduplicar por nombre conservando la señal más rápida (menos latencia = menos congelamiento)
    mejores_por_nombre = {}
    for c in activos:
        clave = re.sub(r'[^a-z0-9]', '', c["nombre"].lower())
        if not clave:
            clave = c["url"]
        
        # Asignar logo oficial si le faltaba
        if not c["logo"] and clave in logos_oficiales:
            c["logo"] = logos_oficiales[clave]

        if clave not in mejores_por_nombre:
            mejores_por_nombre[clave] = c
        else:
            actual = mejores_por_nombre[clave]
            # Preferir menor latencia y resolución HD
            score_nuevo = c["latencia"] - (0.3 if "HD" in c["nombre_raw"].upper() or "1080" in c["nombre_raw"] else 0)
            score_actual = actual["latencia"] - (0.3 if "HD" in actual["nombre_raw"].upper() or "1080" in actual["nombre_raw"] else 0)
            if score_nuevo < score_actual:
                if not c["logo"] and actual["logo"]:
                    c["logo"] = actual["logo"]
                mejores_por_nombre[clave] = c

    # Asignar grupos
    grupos = {}
    for c in mejores_por_nombre.values():
        g = detectar_grupo(c["nombre"], c["tvg_id"], c["grupo_orig"], c["url"])
        c["grupo_final"] = g
        grupos.setdefault(g, []).append(c)

    # Regla de mínimo 9 canales por grupo (excepciones: Ecuador, Marcas principales y Países con canales oficiales)
    excepciones = {"Ecuador", "General"} | {m[0] for m in MARCAS} | set(PAISES_MAP.keys())
    grupos_filtrados = {}
    for g, lista in grupos.items():
        if len(lista) >= 9 or g in excepciones:
            grupos_filtrados[g] = lista
        else:
            grupos_filtrados.setdefault("General", []).extend(lista)

    # Regla de máximo 100 grupos
    if len(grupos_filtrados) > 100:
        orden_tamano = sorted(grupos_filtrados.items(), key=lambda x: len(x[1]), reverse=True)
        top_99 = dict(orden_tamano[:99])
        if "Ecuador" not in top_99 and "Ecuador" in grupos_filtrados:
            top_99["Ecuador"] = grupos_filtrados["Ecuador"]
        for g, lista in orden_tamano[99:]:
            if g != "Ecuador":
                top_99.setdefault("General", []).extend(lista)
        grupos_filtrados = top_99

    # Ordenar: 1. Ecuador, 2. Marcas, 3. Países, 4. Temáticas, 5. General al final
    orden_final = ["Ecuador"]
    for m, _ in MARCAS:
        if m in grupos_filtrados and m not in orden_final:
            orden_final.append(m)
    for p in PAISES_MAP.keys():
        if p in grupos_filtrados and p not in orden_final:
            orden_final.append(p)
    for t, _ in TEMATICAS_MAP:
        if t in grupos_filtrados and t not in orden_final:
            orden_final.append(t)
    for g in sorted(grupos_filtrados.keys()):
        if g not in orden_final and g != "General":
            orden_final.append(g)
    if "General" in grupos_filtrados:
        orden_final.append("General")

    # Escribir archivo M3U final
    epg_urls = "https://iptv-epg.org"
    with open("lista_unificada.m3u", "w", encoding="utf-8") as f:
        f.write(f'#EXTM3U x-tvg-url="{epg_urls}"\n')
        for g in orden_final:
            canales_ordenados = sorted(grupos_filtrados[g], key=lambda x: x["nombre"].lower())
            for c in canales_ordenados:
                f.write(f'#EXTINF:-1 tvg-id="{c["tvg_id"]}" tvg-logo="{c["logo"]}" group-title="{g}",{c["nombre"]}\n')
                for ext in c["extras"]:
                    f.write(f'{ext}\n')
                f.write(f'{c["url"]}\n')

if __name__ == "__main__":
    main()
