// Adresse de l'API FastAPI vue par le navigateur (intégrée au build, voir Dockerfile)
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
