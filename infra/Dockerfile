FROM public.ecr.aws/lambda/python:3.12@sha256:e881ffb725523200aa1c74dc5a111f43b0623038db483cc700a70829fb99db11
COPY requirements.txt .
RUN grep -Eiv '^(pytest|playwright|mypy|ruff|greenlet|psutil|mangum|pyee|iniconfig|librt|ast_serialize|pathspec|pluggy|Pygments)==' requirements.txt > runtime.txt && python -m pip install --no-cache-dir --only-binary=:all: -r runtime.txt && python -m pip check
RUN dnf install -y expat && dnf clean all
COPY backend/ backend/
RUN python -c "from backend.drill import seed,plan,valid; import rasterio,shapely; state=seed(); state['route']=plan(state); assert valid(state)"
CMD ["backend.cloud.handler"]

