import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentification"])
logger = logging.getLogger(get_settings().service_name)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Authentifie un utilisateur et génère un jeton JWT."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        logger.warning("Échec de connexion pour l'adresse %s", payload.email.lower())
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Adresse e-mail ou mot de passe incorrect.",
        )
    if not user.is_active:
        logger.warning("Tentative de connexion sur compte désactivé (user_id=%s)", user.id)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Ce compte utilisateur est désactivé.",
        )

    token, expires_in = create_access_token(user)
    logger.info("Connexion réussie pour user_id=%s role=%s", user.id, user.role)
    return TokenResponse(access_token=token, expires_in=expires_in, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Retourne le profil de l'utilisateur authentifié."""
    return UserOut.model_validate(current_user)


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)) -> dict[str, str]:
    """Enregistre la déconnexion côté audit (la suppression du JWT s'effectue côté client)."""
    logger.info("Déconnexion utilisateur user_id=%s", current_user.id)
    return {"message": "Déconnexion effectuée avec succès."}
