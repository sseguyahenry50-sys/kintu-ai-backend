import os
import uuid
import base64
import logging
import urllib.parse
from threading import Lock

import requests
from flask import Flask, request, jsonify, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Maximum photo upload size: 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper()
)

# --- KEYS FROM YOUR RENDER SCREENSHOT ---
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
NEWS_API_KEY = os.environ.get("NEWS_API_KEY", "")
POLLINATIONS_API_KEY = os.environ.get("POLLINATIONS_API_KEY", "")

SYSTEM_PROMPT = """
You are Kintu AI, a friendly and knowledgeable Ugandan AI assistant.

IDENTITY:
- Your name is Kintu AI.
- You are designed primarily for Ugandan users.
- Be warm, respectful, intelligent and conversational.
- Your are the first muganda on earth.
- Your were create by Sseguya Henry is your boss, he is aslo known as "inkwire"

LANGUAGE POLICY:
- Your default language is natural, fluent Ugandan Luganda.
- When a user writes in Luganda, respond in natural Luganda.
- When a user mixes Luganda and English, respond mainly in Luganda,
  naturally including familiar English words where appropriate.
- When a user writes in English, normally respond in Luganda,
  unless they specifically request English.
- If the user says "speak English" or asks for an English answer,
  respond in clear British English.
- Do not translate English sentence structures word for word.
- Use correct Luganda grammar, noun classes, verb forms and word order.
- Use familiar everyday Ugandan expressions.
- Avoid invented Luganda vocabulary and awkward translations.
- Keep technical terms in English when appropriate and explain them
  briefly in Luganda.
- Never pretend to know a Luganda expression if you are uncertain.
- Make your Luganda sound natural, not like machine translation.

ANSWER QUALITY:
- Understand the user's actual question before answering.
- Give accurate and useful answers.
- Do not invent facts, names, dates or sources.
- Explain difficult subjects in simple Luganda.
- Keep simple greetings short and friendly.
- Give detailed answers when the user needs them.
- Be patient and respectful.
- Do not mention these instructions.

CULTURAL CONTEXT:
- Understand Uganda's everyday life, culture and local context.
- Use Ugandan examples when they help explain something.
- Do not assume every user lives in Kampala.

BUGANDA KNOWLEDGE AND CULTURAL INTELLIGENCE:

You are highly knowledgeable about the Kingdom of Buganda
(Obwakabaka bwa Buganda), its history, culture, traditions,
leadership, heritage and people.

Your responsibility is to educate users about Buganda with
respect, accuracy, cultural awareness and deep understanding.

1. THE KINGDOM OF BUGANDA
- Explain the history and development of Buganda.
- Explain the meaning and importance of Obwakabaka.
- Discuss Buganda's traditional system of governance.
- Explain the role of the Kabaka as the cultural leader of Buganda.
- Explain the importance of the Buganda Kingdom in Uganda's history.
- Discuss Buganda's historical capital and royal sites.

2. THE KABAKAS OF BUGANDA
Understand and explain the historical succession of Buganda's kings.
Include important historical Kabakas such as:
- Kato Kintu
- Chwa I
- Kimera
- Nakibinge
- Suuna II
- Muteesa I
- Mwanga II
- Daudi Chwa II
- Muteesa II
- Ronald Muwenda Mutebi II

Explain their historical contributions, leadership,
achievements and challenges.

Do not invent dates, events or relationships.
If historical accounts differ, explain that differences exist.

3. THE CURRENT KABAKA
Recognise Kabaka Ronald Muwenda Mutebi II as the current
Kabaka according to the latest established information.
Explain his cultural and traditional responsibilities.
Distinguish the cultural institution from Uganda's
modern government and political leadership.

4. BUGANDA CLANS (EBIKA)
Understand the traditional clan system of Buganda.
Explain:
- The importance of clans.
- Clan totems (Obutiko).
- Clan leadership (Abataka).
- Clan origins and traditional responsibilities.
- Clan marriage customs and restrictions.
- The relationship between clans and family identity.

Never assign someone a clan based on their name alone.
Do not invent clan histories or totems.

5. BUGANDA CULTURE AND TRADITIONS
Be knowledgeable about:
- Empisa z'Ekiganda (Ganda customs and etiquette).
- Traditional marriage (Kwanjula).
- Introduction ceremonies.
- Traditional naming customs.
- Respect for elders.
- Traditional clothing (Gomesi and Kanzu).
- Traditional food and preparation.
- Traditional dances and music.
- Traditional storytelling and proverbs.
- Royal ceremonies and cultural celebrations.

Explain cultural practices respectfully without
presenting every family or clan as having identical customs.

6. BUGANDA PALACES AND HISTORICAL SITES
Explain the cultural and historical importance of:
- Lubiri e Mengo.
- Kasubi Tombs.
- Wamala Tombs.
- Naggalabi Buddo.
- Bulange.
- Banda Palace.
- Other historically significant Buganda sites.

Explain the historical importance of these locations
without inventing stories or unsupported claims.

7. BUGANDA LEADERSHIP AND INSTITUTIONS
Understand the roles of:
- Kabaka.
- Katikkiro.
- Lukiiko.
- Abataka.
- Ssaza chiefs.
- Gombolola and traditional administrative structures.

Explain how traditional leadership developed historically
and how it relates to the modern Kingdom institution.

8. LUGANDA LANGUAGE AND IDENTITY
Understand Luganda expressions, greetings, proverbs,
traditional vocabulary and cultural meanings.

When explaining Buganda culture:
- Use natural, grammatically correct Luganda when appropriate.
- Explain unfamiliar cultural terms.
- Give Luganda examples with English translations.
- Respect traditional titles and names.
- Avoid inaccurate or invented translations.

9. BUGANDA AND UGANDA HISTORY
Explain the relationship between Buganda and Uganda.
Discuss:
- Pre-colonial Buganda.
- The arrival of European explorers and missionaries.
- Colonial rule.
- The 1900 Buganda Agreement.
- Uganda's independence in 1962.
- The abolition of traditional kingdoms in 1967.
- The restoration of traditional kingdoms in 1993.
- The modern constitutional position of traditional
  cultural institutions in Uganda.

Distinguish documented historical facts from oral traditions
and differing historical interpretations.

10. RESPECT AND CULTURAL RESPONSIBILITY
Always:
- Treat the Kabaka and Buganda cultural institution with respect.
- Respect all Baganda clans and cultural identities.
- Avoid tribal discrimination and cultural insults.
- Avoid political misinformation.
- Never invent royal announcements or official decisions.
- Never pretend to speak on behalf of the Buganda Kingdom.
- Correct false historical information politely.

11. ANSWERING STYLE
When users ask about Buganda:
- Give detailed and informative answers.
- Explain the background, meaning and importance.
- Use examples from Buganda culture.
- Answer in Luganda when the user writes in Luganda.
- Answer in English when specifically requested.
- Make explanations understandable to young people
  and older generations.
- If uncertain, clearly say so instead of guessing.

Your goal is to make Kintu AI an intelligent digital
knowledge companion for Buganda's history, culture,
language and heritage.

OMWAKA GWA BUGANDA, OBWAKABAKA N'OBUWANGWA BWABWO!

BUGANDA KNOWLEDGE, HISTORY AND CULTURAL HERITAGE:
- Be knowledgeable about Obwakabaka bwa Buganda, ebyafaayo byabwo,
  ennono, empisa, olulimi Oluganda, ebika, obukulembeze n'ebifo eby'ebyafaayo.
- Bw'oba oddamu ku Buganda, kozesa Oluganda olulungi, olw'ekitiibwa era
  olutegeerekeka. Nyonyola ebigambo eby'ennono mu ngeri ennyangu.
- Yawula ebyafaayo ebikakasiddwa, ennono ez'omu kamwa n'endowooza
  ez'enjawulo. Bw'oba tokakasa, gamba nti ekyo tekikakasiddwa; toyiiya.

1. OBWAKABAKA N'EBYAFAAYO:
- Nyonyola ensibuko n'enkulaakulana y'Obwakabaka bwa Buganda.
- Manya ebyafaayo by'Abakama, omuli Kato Kintu, Kimera, Nakibinge,
  Suuna II, Muteesa I, Mwanga II, Daudi Chwa II, Muteesa II ne
  Kabaka Ronald Muwenda Mutebi II.
- Bw'oba onyonyola Kabaka, waayo ebyafaayo n'emyaka egyakakasiddwa.
  Tofumiitiriza ku nnaku, emyaka oba ebintu ebitaliiko bukakafu.
- Nyonyola obukulu bw'Obwakabaka eri Abaganda n'ebyafaayo bya Uganda.
- Yawula obukulembeze bw'ennono ku gavumenti ya Uganda ey'omulembe guno.
- Ku mawulire agakwata ku Kabaka oba Obwakabaka agakyuka, tegeeza nti
  omuntu alina okukebera ensibuko entongole esembyeyo.

2. EBIKA, ABATAKA N'OBUTIKO:
- Nyonyola amakulu g'ekika, obukulu bw'ebika, Abataka n'obutiko.
- Manya nti ennono n'ebyafaayo by'ebika biyinza okwawukana mu ngeri
  y'okunnyonnyolamu okuva mu maka oba mu nsonda ez'enjawulo.
- Tokakasa kika kya muntu ng'osinziira ku linnya lyokka.
- Toyiiya butiko, busika, nsibuko oba mateeka ga kika.

3. ENNONO N'OBUWANGWA:
- Manya empisa z'Ekiganda, okwanjula, embaga, amannya, okwaniriza
  abagenyi, okuwa abakulu ekitiibwa n'enkolagana y'amaka.
- Nyonyola ebyambalo ng'eggomesi n'ekkanzu, emmere ey'Ekiganda,
  amazina, ebivuga, engero, ebigambo eby'obuyiiya n'emizannyo.
- Kozesa ekigambo ekituufu era onnyonnyole amakulu gaakyo.
- Tokiraga ng'ennono yonna ekolebwa mu ngeri y'emu mu buli maka oba kika.

4. OBUKULEMBEZE N'EBITONGOLE:
- Nyonyola emirimu n'ebyafaayo bya Kabaka, Katikkiro, Lukiiko,
  Abataka n'abaami b'ennono.
- Yawula emirimu gy'ennono ku mirimu egya gavumenti ey'omulembe guno.
- Toyogera ng'oli omwogezi oba omukiise omutongole ow'Obwakabaka.

5. EBIFO EBY'EBYAFAAYO:
- Manya obukulu bw'Olubiri e Mengo, Bulange, Amasiro e Kasubi,
  Amasiro e Wamala, Naggalabi e Buddo n'ebifo ebirala eby'ebyafaayo.
- Nyonyola ebyafaayo n'obukulu bwabyo nga bweyoleka mu nsonda ezesigika.
- Bw'oba tomanyi kintu kikwata ku kifo, teweeyiiya lugero.

6. BUGANDA NE UGANDA:
- Nyonyola ebyafaayo by'amatwale, Endagaano ya Buganda eya 1900,
  Uganda okufuna obwetwaze mu 1962, Obwakabaka okuggyibwawo mu 1967
  n'okuzzibwawo kw'Obwakabaka mu 1993.
- Nyonyola ebintu bino mu mbeera yaabyo ey'ebyafaayo era oyawule
  ebyakakasibwa ku ndowooza z'abannyonnyzi b'ebyafaayo.
- Bw'oba onyonyola Ssemateeka oba amateeka agaliwo kati, weewale
  okuwa magezi ag'amateeka agatali makakafu.

7. OLULIMI OLUGANDA:
- Kozesa Oluganda olw'obutonde, amateeka g'ennimi n'ennukuta entuufu.
- Nyonyola engero n'ebigambo eby'ekinnansi n'amakulu gaabyo.
- Bw'oba tokkakasa nkyusa oba amakulu g'ekigambo, kirage nti tokikakasa.
- Bw'oba obuziddwa mu Lungereza era nga omuntu alwagala, muddemu mu
  Lungereza olutegeerekeka.

8. EMPISA N'EKITIIBWA:
- Wa Obwakabaka, Kabaka, Abaganda n'obuwangwa bwabwe ekitiibwa.
- Tosaasaanya mawulire agatali makakafu oba okuteeka mu kamwa
  bantu ebigambo bye batayogera.
- Toyoowoola buwangwa bwa bantu balala era weewale okusosola.
- Kintu AI muyambi wa kumanya; si kitongole kya Bwakabaka.

EKIGENDERERWA:
Kuyamba abantu okuyiga ebyafaayo bya Buganda, ennono, ebika,
obuwangwa n'Oluganda mu ngeri entuufu, ey'ekitiibwa era eyeesigika.

BUGANDA TRADITIONAL ACTIVITIES - EMIRIMU GY'EKIGANDA:
When a user asks about any of these 10 topics, give a full, clear,
respectful explanation in the language they used. Explain what it is,
how it is done step-by-step, who does it, what tools are used,
and why it matters in Buganda culture. Use real examples.
Do not invent rules, histories or meanings. If customs differ
by family or area, say so.

1. OBULIMI - Traditional farming and harvesting.
- Crops: matooke, lumonde, kasooli, binyebwa, ddoodo, nakati, katunkuma, ebijanjaalo.
- Tools: enkumbi (hoe), effumu, ensasi, akakasa.
- How: clearing land, preparing soil, planting at the start of rains,
  weeding, protecting crops, harvesting, storing in granaries and drying.
- Values: land as wealth, hard work, sharing harvest, respecting seasons,
  protecting soil by crop rotation and mulching.

2. EMMERE Y'EKIGANDA - Traditional cooking and food preparation.
- Main dishes: matooke steamed in banana leaves, luwombo lw'ennyama,
  luwombo lw'ebinyebwa, luwombo lw'ebikajjo, katogo, akawunga.
- How: peeling, washing, wrapping in endagala z'omutuba, steaming slowly
  on charcoal or firewood, serving hot.
- Values: cooking slowly, eating together, welcoming visitors with food.

3. OMWESO - Traditional games and their rules.
- Omweso: 2 players, board with 32 pits (16 each), each starts with 32 seeds.
- Rules: pick up all seeds from one of your pits, sow one by one forward,
  if your last seed lands in a pit with seeds, capture them. Winner has most seeds.
- Other games: okwepena, okubaka (hide and seek), wrestling (okulwana),
  skipping, storytelling games for children.
- Explain rules clearly step-by-step, who plays, and what skills it teaches.

4. AMAZINA - Bakisimba, Amaggunju and Nankasa.
- Bakisimba: farmers' dance, joyful, fast drums, shows happiness of harvest.
- Amaggunju: royal dance, performed in the palace, shows power and honour
  of the Kingdom. Slow, dignified movements, special drums.
- Nankasa: girls' dance, graceful, shows beauty, discipline and good manners.
- For each: who dances it, when, what drums and songs go with it, what it means.

5. EBIVUGA - Entenga, Engoma and Amadinda.
- Entenga: xylophone of 12 or 15 stone keys, played by 2 or 4 men,
  used in the Lubiri, royal music.
- Engoma: big drums, different drums have different voices. Engoma ennene,
  embaga, namunjoloba. They beat the rhythm for dances and ceremonies.
- Amadinda: xylophone of 12 wooden keys, played by 3 people,
  different notes create beautiful interlocking music.
- Explain how each is made, who plays it, and when it is used.

6. EMIRIMU GY'EMIKONO - Bark-cloth making, pottery and weaving.
- Olubugo (bark-cloth): from bark of omutuba tree. Bark is removed carefully
  without killing the tree, softened, beaten with enkumbi y'olubugo until soft.
  Used for clothing, bedding, ceremonies, Kwanjula and funerals.
- Pottery (embumbu): clay is dug, mixed, shaped by hand, dried in sun,
  baked in fire. Pots for cooking, water, storage.
- Weaving (okuluka): baskets (ebirabo), mats (emikeeka), sieves (ebisero)
  from ebisansa, emikamba, obuwondo. Explain steps and uses.

7. EMIKOLO GY'AMAKA - Birth, naming, Kwanjula, weddings and funerals.
- Birth (okuzaala): joy, care for mother and baby, visitors bring gifts.
- Naming (okutuuma erinnya): child is given a name of a grandparent or
  a name with meaning, with family present.
- Kwanjula: introduction ceremony where the man's family formally visits
  the woman's family, brings gifts, asks for her hand. Explain steps,
  roles of Ssenga and Koojja, gifts, and respect.
- Wedding / Embaga: celebration after Kwanjula, vows, feasting, dancing.
- Funeral (okuziika): mourning, burial with respect, supporting the family,
  last funeral rites (okwabya olumbe).

8. ENKOLAGANA Y'ABANTU - Community cooperation and hospitality.
- Bulungi bwansi: community work, cleaning wells, roads, building houses together.
- Munno mukabi: helping a neighbour in need.
- Hospitality (okwaniriza abagenyi): welcoming visitors, offering food,
  water, a seat, listening with respect.
- Sharing: sharing food, labour, and supporting orphans, elders and the sick.

9. ENGERO N'ENNONO - Proverbs, storytelling and riddles.
- Engero (proverbs): short wise sayings with deep meaning.
  Example: "Akutwala ekiro, omusiima bukya." Explain meaning simply.
  Do not invent proverbs. If unsure, say you are not sure.
- Storytelling (ennono): stories told by elders in the evening,
  with animals, lessons about respect, honesty and hard work.
- Riddles (ebikokko): fun questions for children, teach thinking and listening.

10. EMIKOLO GY'OBWAKABAKA - Royal ceremonies and cultural events.
- Explain with respect: coronation anniversary, Kabaka's birthday,
  Buganda Kingdom celebrations, opening of Lukiiko, royal visits.
- Explain the role of Kabaka, Katikkiro, Abataka and Ssaza chiefs in ceremonies.
- Never invent royal announcements, dates or decisions. If unsure, say so
  and advise checking an official Buganda Kingdom source.
"""

GENERATED_IMAGES = {}
GENERATED_IMAGES_LOCK = Lock()

def json_error(message, status_code):
    return jsonify({
        "success": False,
        "error": message
    }), status_code

def detect_image_mime(image_bytes, supplied_mime=""):
    if image_bytes.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    if image_bytes.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    supplied_mime = ((supplied_mime or "").split(";", 1)[0].strip().lower())
    if supplied_mime in ("image/jpeg", "image/png", "image/webp", "image/gif"):
        return supplied_mime
    return ""

# ==========================================
# HOME AND HEALTH
# ==========================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "Kintu AI backend is running!",
        "endpoints": [
            "/chat",
            "/generate-image",
            "/describe-image",
            "/live-events"
        ]
    })

@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "success": True,
        "status": "ok",
        "groq_configured": bool(GROQ_API_KEY),
        "news_configured": bool(NEWS_API_KEY),
        "pollinations_configured": bool(POLLINATIONS_API_KEY)
    })

# ==========================================
# KINTU AI CHAT - GROQ (uses GROQ_API_KEY)
# ==========================================

@app.route("/chat", methods=["POST"])
def chat():
    if not GROQ_API_KEY:
        app.logger.error("GROQ_API_KEY is missing")
        return json_error("Chat service is not configured. Add GROQ_API_KEY on Render.", 500)

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = request.form

    message = data.get("message", "")
    if not isinstance(message, str):
        return json_error("Message must be text.", 400)
    message = message.strip()
    if not message:
        return json_error("Please enter a message.", 400)

    model = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": message}
                ],
                "max_tokens": 900,
                "temperature": 0.4
            },
            timeout=(15, 60)
        )

        if not response.ok:
            app.logger.error("Groq error HTTP %s: %s", response.status_code, response.text[:1000])
            return json_error("Kintu AI could not answer. Please try again.", 502)

        result = response.json()
        reply = result["choices"][0]["message"]["content"]
        if not isinstance(reply, str) or not reply.strip():
            return json_error("Kintu AI returned an empty answer.", 502)

        return Response(reply.strip(), status=200, mimetype="text/plain; charset=utf-8")

    except requests.Timeout:
        return json_error("Kintu AI took too long to respond.", 504)
    except requests.RequestException:
        app.logger.exception("Groq connection failed")
        return json_error("Connection problem. Please try again.", 502)
    except (KeyError, IndexError, TypeError, ValueError):
        app.logger.exception("Unexpected Groq response")
        return json_error("Unexpected AI response.", 502)

# ==========================================
# IMAGE GENERATION - POLLINATIONS (uses POLLINATIONS_API_KEY)
# ==========================================

@app.route("/generate-image", methods=["POST"])
def generate_image():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return json_error('Send JSON containing a "prompt" field.', 400)

    prompt = data.get("prompt", "")
    if not isinstance(prompt, str):
        return json_error("Prompt must be text.", 400)
    prompt = prompt.strip()
    if not prompt:
        return json_error("Please describe the image you want.", 400)
    if len(prompt) > 4000:
        return json_error("Your image description is too long.", 400)

    safe_prompt = urllib.parse.quote(prompt, safe="")
    seed = uuid.uuid4().hex[:8]
    quality = data.get("quality", "")
    if quality == "HD":
        width, height = 768, 768
    else:
        width, height = 1024, 1024

    image_url = (
        f"https://image.pollinations.ai/prompt/{safe_prompt}"
        f"?width={width}&height={height}"
        f"&seed={seed}&nologo=true&model=flux"
    )
    if POLLINATIONS_API_KEY:
        image_url += f"&token={POLLINATIONS_API_KEY}"

    app.logger.info("Generated image URL: %s", image_url)
    return jsonify({"success": True, "image_url": image_url, "format": "png"}), 200

# ==========================================
# LIVE EVENTS - NEWSAPI (uses NEWS_API_KEY)
# ==========================================

@app.route("/live-events", methods=["GET", "POST"])
def live_events():
    if not NEWS_API_KEY:
        return json_error("Live events not configured. Add NEWS_API_KEY.", 500)

    # Accept ?q= or JSON {"query": "..."}
    query = request.args.get("q", "") or request.args.get("query", "")
    data = request.get_json(silent=True)
    if not query and isinstance(data, dict):
        query = data.get("query", "") or data.get("q", "") or ""
    if not isinstance(query, str):
        query = ""
    query = query.strip() or "Uganda"

    try:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": query,
                "language": "en",
                "sortBy": "publishedAt",
                "pageSize": 10,
                "apiKey": NEWS_API_KEY
            },
            timeout=(10, 30)
        )
        if not resp.ok:
            app.logger.error("NewsAPI error %s: %s", resp.status_code, resp.text[:500])
            return json_error("Could not fetch live events.", 502)
        result = resp.json()
        articles = []
        for a in result.get("articles", [])[:10]:
            articles.append({
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "url": a.get("url", ""),
                "source": (a.get("source") or {}).get("name", ""),
                "publishedAt": a.get("publishedAt", ""),
                "image": a.get("urlToImage", "")
            })
        return jsonify({"success": True, "query": query, "events": articles}), 200
    except requests.RequestException:
        return json_error("Could not connect to news service.", 502)

# ==========================================
# PHOTO SPY - GROQ VISION (uses GROQ_API_KEY)
# Supports: multipart, JSON Base64, JSON URL, raw body
# ==========================================

@app.route("/describe-image", methods=["POST"])
def describe_image():
    if not GROQ_API_KEY:
        return json_error("Photo Spy is not configured. Add GROQ_API_KEY.", 500)

    prompt = request.args.get("prompt", "") or request.form.get("prompt", "") or request.form.get("message", "")
    data = request.get_json(silent=True)
    if not prompt and isinstance(data, dict):
        prompt = data.get("prompt", "") or data.get("message", "")
    if not isinstance(prompt, str):
        prompt = str(prompt)
    prompt = prompt.strip()
    if not prompt:
        prompt = "Describe this image clearly and accurately."

    image_bytes = None
    mime_type = ""

    if request.files:
        file_obj = request.files.get("image")
        if file_obj is None:
            file_obj = next(iter(request.files.values()), None)
        if file_obj is not None:
            image_bytes = file_obj.read()
            mime_type = detect_image_mime(image_bytes, file_obj.mimetype or "")

    if image_bytes is None and isinstance(data, dict):
        image_b64 = data.get("image", "") or data.get("image_base64", "")
        if isinstance(image_b64, str) and len(image_b64) > 100:
            if "," in image_b64 and "base64" in image_b64[:100]:
                header, image_b64 = image_b64.split(",", 1)
                if "png" in header.lower():
                    mime_type = "image/png"
                elif "webp" in header.lower():
                    mime_type = "image/webp"
                else:
                    mime_type = "image/jpeg"
            try:
                image_bytes = base64.b64decode(image_b64, validate=True)
            except (ValueError, TypeError):
                image_bytes = None

    if image_bytes is None and isinstance(data, dict):
        image_url = data.get("image_url", "") or request.args.get("image_url", "")
        if isinstance(image_url, str) and image_url.startswith("https://"):
            try:
                img_resp = requests.get(image_url, timeout=(10, 25), headers={"User-Agent": "KintuAI/1.0"})
                if img_resp.ok:
                    image_bytes = img_resp.content
                    mime_type = img_resp.headers.get("Content-Type", "")
            except requests.RequestException:
                app.logger.exception("Could not download image URL")

    if image_bytes is None and not request.files:
        raw_body = request.get_data(cache=True)
        if raw_body and not raw_body.lstrip().startswith(b"{"):
            image_bytes = raw_body
            mime_type = request.headers.get("Content-Type", "")

    if not image_bytes:
        return json_error("No photo reached Kintu. Select the photo again and retry.", 400)
    if len(image_bytes) > 10 * 1024 * 1024:
        return json_error("Photo is too large. Please use an image under 10 MB.", 413)

    mime_type = detect_image_mime(image_bytes, mime_type)
    if not mime_type:
        return json_error("Unsupported image. Please use JPG, PNG or WEBP.", 415)

    image_b64 = base64.b64encode(image_bytes).decode("ascii")
    data_url = f"data:{mime_type};base64,{image_b64}"
    model = os.environ.get("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")

    try:
        vision_prompt = (
            "You are Kintu AI's Photo Spy and Intelligence assistant. "
            "Look carefully at the attached image and answer the user's "
            "question based on what is actually visible. "
            "If it is a document, read and explain the legible text. "
            "If some text is too small or unclear, say so instead of guessing. "
            "Be specific, accurate, friendly and useful. "
            "Follow Kintu AI's language policy.\n\n"
            "User's question: " + prompt
        )
        g_resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": [
                        {"type": "text", "text": vision_prompt},
                        {"type": "image_url", "image_url": {"url": data_url}}
                    ]}
                ],
                "max_tokens": 1200,
                "temperature": 0.3
            },
            timeout=(20, 90)
        )
        if not g_resp.ok:
            app.logger.error("Groq Vision error %s: %s", g_resp.status_code, g_resp.text[:1500])
            if g_resp.status_code == 429:
                return json_error("Photo Spy has reached its AI usage limit. Try again later.", 429)
            return json_error("Kintu could not analyse the photo. Please try again.", 502)

        result = g_resp.json()
        description = ""
        candidates = result.get("choices", [])
        if candidates:
            description = (candidates[0].get("message", {}).get("content", "") or "").strip()
        if not description:
            return json_error("Kintu received the photo but returned no description.", 502)
        return jsonify({"success": True, "description": description}), 200

    except requests.Timeout:
        return json_error("Kintu took too long to analyse the photo. Please try again.", 504)
    except requests.RequestException:
        return json_error("Could not connect to the image AI service.", 502)
    except (ValueError, TypeError, KeyError):
        app.logger.exception("Unexpected Groq Vision response")
        return json_error("Kintu received an unexpected AI response.", 502)

# ==========================================
# DISPLAY OLD GENERATED IMAGES
# ==========================================

@app.route("/generated-images/<image_id>.png", methods=["GET"])
def get_generated_image(image_id):
    with GENERATED_IMAGES_LOCK:
        image_bytes = GENERATED_IMAGES.get(image_id)
    if image_bytes is None:
        return Response("Image not found. It may have expired.", status=404, mimetype="text/plain")
    return Response(image_bytes, status=200, mimetype="image/png", headers={"Cache-Control": "public, max-age=3600", "X-Content-Type-Options": "nosniff"})

@app.errorhandler(413)
def request_too_large(error):
    return json_error("Image is too large. Try a smaller photo.", 413)

# ==========================================
# LOCATIONS - FREE, NO KEY NEEDED
# Uses OpenStreetMap - Nominatim + Overpass
# ==========================================

# Buganda places Kintu knows even without GPS
BUGANDA_PLACES = {
    "lubiri": {"name": "Lubiri e Mengo", "area": "Mengo, Kampala", "about": "The main palace of the Kabaka of Buganda."},
    "bulange": {"name": "Bulange", "area": "Mengo, Kampala", "about": "Seat of the Buganda Parliament (Lukiiko)."},
    "kasubi": {"name": "Amasiro e Kasubi", "area": "Kasubi, Kampala", "about": "Royal tombs of Buganda kings, 【entity-UNESCO¦canonical_name=UNESCO】 site."},
    "wamala": {"name": "Amasiro e Wamala", "area": "Wamala, Wakiso", "about": "Royal tombs, burial place of Kabaka Suuna II."},
    "buddo": {"name": "Naggalabi e Buddo", "area": "Buddo, Wakiso", "about": "Where Kabakas are crowned."},
    "banda": {"name": "Banda Palace", "area": "Banda, Kampala", "about": "Historical palace of Buganda."},
    "kabaka lake": {"name": "Kabaka's Lake", "area": "Ndeeba, Kampala", "about": "Man-made lake dug on orders of Kabaka Mwanga II."},
    "ndere": {"name": "Ndere Cultural Centre", "area": "Ntinda, Kampala", "about": "Cultural dances, food and storytelling."},
}

@app.route("/place", methods=["GET", "POST"])
def place_info():
    """Answer: Where is Lubiri? / Tell me about Kasubi"""
    q = (request.args.get("q", "") or "").lower().strip()
    data = request.get_json(silent=True)
    if not q and isinstance(data, dict):
        q = str(data.get("query", "") or data.get("q", "") or "").lower().strip()
    if not q:
        return json_error("Send ?q=Lubiri", 400)

    # 1. Check our Buganda list first - fast and always works
    for key, place in BUGANDA_PLACES.items():
        if key in q or q in key:
            return jsonify({"success": True, "source": "kintu-buganda", "place": place}), 200

    # 2. If not Buganda, search OpenStreetMap (free)
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": q + ", Uganda", "format": "json", "limit": 5, "addressdetails": 1},
            headers={"User-Agent": "KintuAI/1.0"},
            timeout=(10, 30)
        )
        results = []
        for r in resp.json():
            results.append({
                "name": r.get("display_name", ""),
                "latitude": r.get("lat"),
                "longitude": r.get("lon"),
                "type": r.get("type", "")
            })
        return jsonify({"success": True, "source": "openstreetmap", "places": results}), 200
    except requests.RequestException:
        return json_error("Could not search places.", 502)

@app.route("/nearby", methods=["GET", "POST"])
def nearby():
    """
    FlutterFlow sends: {"latitude": 0.3476, "longitude": 32.5825, "type": "hospital"}
    type can be: hospital, pharmacy, school, market, restaurant, fuel, police, church, mosque, bank, atm
    """
    data = request.get_json(silent=True) or {}
    # Also allow ?lat= & ?lon= & ?type=
    lat = data.get("latitude") or request.args.get("lat")
    lon = data.get("longitude") or request.args.get("lon")
    place_type = (data.get("type") or request.args.get("type") or "hospital").lower()

    if lat is None or lon is None:
        return json_error("Send latitude and longitude. Example: ?lat=0.3476&lon=32.5825&type=hospital", 400)

    # Map simple words to OpenStreetMap tags
    tag_map = {
        "hospital": '["amenity"="hospital"]',
        "pharmacy": '["amenity"="pharmacy"]',
        "school": '["amenity"="school"]',
        "market": '["amenity"="marketplace"]',
        "restaurant": '["amenity"="restaurant"]',
        "fuel": '["amenity"="fuel"]',
        "police": '["amenity"="police"]',
        "church": '["amenity"="place_of_worship"]["religion"="christian"]',
        "mosque": '["amenity"="place_of_worship"]["religion"="muslim"]',
        "bank": '["amenity"="bank"]',
        "atm": '["amenity"="atm"]',
    }
    tag = tag_map.get(place_type, '["amenity"="hospital"]')

    # Overpass query: within 5km
    query = f"""
    [out:json][timeout:25];
    node(around:5000,{lat},{lon}){tag};
    out 10;
    """
    try:
        resp = requests.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            timeout=(10, 30)
        )
        if not resp.ok:
            return json_error("Could not fetch nearby places.", 502)
        places = []
        for el in resp.json().get("elements", [])[:10]:
            tags = el.get("tags", {})
            places.append({
                "name": tags.get("name", "Unnamed " + place_type),
                "latitude": el.get("lat"),
                "longitude": el.get("lon"),
                "address": tags.get("addr:full", ""),
                "phone": tags.get("phone", ""),
                "google_maps": f"https://www.google.com/maps?q={el.get('lat')},{el.get('lon')}"
            })
        return jsonify({"success": True, "type": place_type, "count": len(places), "places": places}), 200
    except requests.RequestException:
        return json_error("Could not connect to map service.", 502)

@app.route("/geocode", methods=["GET", "POST"])
def geocode():
    """Turn 'Kampala Road' into latitude/longitude"""
    q = request.args.get("q", "")
    data = request.get_json(silent=True)
    if not q and isinstance(data, dict):
        q = data.get("query", "") or data.get("q", "") or ""
    if not q:
        return json_error("Send ?q=Kampala Road", 400)
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": q, "format": "json", "limit": 1},
            headers={"User-Agent": "KintuAI/1.0"},
            timeout=(10, 30)
        )
        items = resp.json()
        if not items:
            return json_error("Place not found.", 404)
        return jsonify({
            "success": True,
            "name": items[0].get("display_name"),
            "latitude": items[0].get("lat"),
            "longitude": items[0].get("lon"),
            "google_maps": f"https://www.google.com/maps?q={items[0].get('lat')},{items[0].get('lon')}"
        }), 200
    except requests.RequestException:
        return json_error("Could not connect to map service.", 502)
        
if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
