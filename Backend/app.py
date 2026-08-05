import json
import os
from flask import Flask, jsonify, Response, stream_with_context, request, make_response
from dotenv import load_dotenv
from agents.coordinator_agent import CoordinatorAgent
from database.db import SessionLocal
from database.models import Idea
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
load_dotenv(override=True)

app = Flask(__name__)

@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        resp = make_response("", 204)
        resp.headers["Access-Control-Allow-Origin"] = "*"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
        resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return resp


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response



@app.route("/analyze-stream")
def analyze_stream():
    idea = request.args.get("idea", "").strip()
    if not idea:
        return jsonify({"error": "idea parameter required"}), 400

    def generate():
        coordinator = CoordinatorAgent()
        try:
            for event_type, data in coordinator.process_idea_stream(idea):
                yield f"data: {json.dumps({'type': event_type, 'data': data})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': {'message': str(e)}})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.route("/analyze/<path:idea>")
def analyze(idea):

    try:

        logger.info(f"Analyzing idea: {idea}")

        coordinator = CoordinatorAgent()

        result = coordinator.process_idea(idea)

        return jsonify(result)

    except Exception as e:

        logger.exception(e)

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/ideas")
def get_ideas():

    db = SessionLocal()

    try:

        ideas = db.query(Idea).all()

        return jsonify([
            {
                "id": idea.id,
                "idea_name": idea.idea_name,
                "domain": idea.domain,
                "innovation_score": idea.innovation_score,
            }
            for idea in ideas
        ])

    except Exception as e:

        logger.exception(e)

        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

    finally:

        db.close()


@app.route("/ideas/<int:idea_id>", methods=["GET"])
def get_idea(idea_id):
    db = SessionLocal()
    try:
        idea = db.query(Idea).filter(Idea.id == idea_id).first()
        if not idea:
            return jsonify({"error": "Not found"}), 404
        return jsonify({
            "id": idea.id,
            "idea_name": idea.idea_name,
            "domain": idea.domain,
            "innovation_score": idea.innovation_score,
            "full_report": json.loads(idea.full_report) if idea.full_report else None,
        })
    finally:
        db.close()


@app.route("/ideas/<int:idea_id>", methods=["DELETE"])
def delete_idea(idea_id):
    db = SessionLocal()
    try:
        idea = db.query(Idea).filter(Idea.id == idea_id).first()
        if not idea:
            return jsonify({"error": "Not found"}), 404
        db.delete(idea)
        db.commit()
        return jsonify({"deleted": idea_id})
    finally:
        db.close()


@app.route("/ideas", methods=["DELETE"])
def delete_all_ideas():
    db = SessionLocal()
    try:
        count = db.query(Idea).delete()
        db.commit()
        return jsonify({"deleted": count})
    finally:
        db.close()


@app.route("/health")
def health():

    return jsonify({

        "status": "healthy",

        "service": "AI Innovation and Patent Assistant"

    })


@app.route("/db-status")
def db_status():

    db = SessionLocal()

    try:

        db.execute(text("SELECT 1"))

        return jsonify({

            "database": "connected"

        })

    except Exception as e:

        return jsonify({

            "database": "disconnected",

            "error": str(e)

        }), 500

    finally:

        db.close()

@app.route("/ollama-status")
def ollama_status():
    import requests as req
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    model = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
    try:
        r = req.get(f"{ollama_url}/api/tags", timeout=3)
        models = [m["name"] for m in r.json().get("models", [])]
        available = any(model.split(":")[0] in m for m in models)
        return jsonify({"available": available, "model": model, "models": models})
    except Exception:
        return jsonify({"available": False, "model": model, "models": []})


@app.route("/corpus-size")
def corpus_size():
    try:
        from services.vector_store import count
        return jsonify({"count": count()})
    except Exception as e:
        return jsonify({"count": 0, "error": str(e)})


@app.route("/ingest", methods=["POST"])
def ingest_route():
    body = request.get_json(silent=True) or {}
    embed_provider = body.get("embed_provider", os.getenv("EMBED_PROVIDER", "together"))

    def generate():
        from pipeline.ingest import ingest
        os.environ["EMBED_PROVIDER"] = embed_provider
        try:
            for event in ingest():
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@app.errorhandler(Exception)
def handle_exception(e):

    logger.exception(e)

    return jsonify({

        "success": False,

        "error": str(e)

    }), 500

if __name__ == "__main__":
    app.run( host="0.0.0.0",port=5000,debug=False,threaded=True,)