import logging
from flask import Flask, jsonify, request, render_template
from config import Config
from backend.database.connection import init_pool
from backend.routes import health, jobs


def create_app(config_class=Config):
    app = Flask(
    __name__,
    static_folder="public/static",
    static_url_path="/static",
    template_folder="templates"
)
    app.config.from_object(config_class)

    logging.basicConfig(level=logging.INFO)
    init_pool(app.config["DATABASE_URL"], app.config["DB_POOL_MAX"])

    app.register_blueprint(health.bp)
    app.register_blueprint(jobs.bp)

    @app.get('/')
    def home():
        return render_template('index.html', app_name=app.config['APP_NAME'])

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return resp

    @app.errorhandler(404)
    def not_found(_e):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return "Not found", 404

    @app.errorhandler(500)
    def server_error(_e):
        # Never leak stack traces
        return jsonify({"error": "Something went wrong"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)
