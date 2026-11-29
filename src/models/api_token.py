"""
API Token database model.

Legacy token rows are retained until the standalone migration.
"""

from datetime import datetime
from src.database import db

class APIToken(db.Model):
    """Historical personal API token record."""

    __tablename__ = 'api_token'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=True)  # User-friendly label (e.g., "n8n", "CLI")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)
    revoked = db.Column(db.Boolean, default=False, nullable=False, index=True)
    # Historical scopes stored as JSON. NULL denoted full access.
    scopes = db.Column(db.Text, nullable=True)
    # OIDC client ID of the app that created the token through
    # POST /api/v1/tokens/exchange; NULL for a token made in Account settings.
    sso_client_id = db.Column(db.String(255), nullable=True)

    # Relationship to User
    user = db.relationship('User', backref=db.backref('api_tokens', lazy=True, cascade='all, delete-orphan'))

    def __repr__(self):
        return f"APIToken(name='{self.name}', user_id={self.user_id}, revoked={self.revoked})"
