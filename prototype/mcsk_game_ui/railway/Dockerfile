FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY prototype/mcsk_ecosystem/run.py prototype/mcsk_ecosystem/run.py
COPY prototype/mcsk_ecosystem/mcsk_ecosystem/ prototype/mcsk_ecosystem/mcsk_ecosystem/
COPY prototype/mcsk_game_ui/fixed_scene_v1/static/ prototype/mcsk_game_ui/fixed_scene_v1/static/
COPY experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/reference_runtime.py experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/consumer-policy.json experiments/mcsk_v0_pilot_05_readiness/m_runtime_design/

USER 65534:65534

EXPOSE 8000

CMD ["sh", "-c", "exec python -B prototype/mcsk_ecosystem/run.py serve --host 0.0.0.0 --port \"${PORT:-8000}\" --factory mcsk_ecosystem.live_session:create_live_mine_world_service --static-dir prototype/mcsk_game_ui/fixed_scene_v1/static"]
