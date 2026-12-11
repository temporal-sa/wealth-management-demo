# The Microsoft Agent Framework (.NET) Temporal worker (src/dotnet/agent_framework/Durable), published as a
# framework-dependent app. Built from the repository root. Configured only through the environment, as the other
# workers (Redis from REDIS_URL, or REDIS_HOST, REDIS_PORT and REDIS_PASSWORD).
FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src/dotnet
# global.json pins the SDK's feature band; the project files first, so the restore is a layer of its own
COPY src/dotnet/global.json ./
COPY src/dotnet/agent_framework/Common/Common.csproj agent_framework/Common/
COPY src/dotnet/agent_framework/Durable/Durable.csproj agent_framework/Durable/
RUN dotnet restore agent_framework/Durable/Durable.csproj
COPY src/dotnet/agent_framework/Common agent_framework/Common
COPY src/dotnet/agent_framework/Durable agent_framework/Durable
RUN dotnet publish agent_framework/Durable/Durable.csproj -c Release --no-restore -o /out

FROM mcr.microsoft.com/dotnet/runtime:10.0
COPY --from=build /out /app
COPY data /app/data
ENV DATA_DIR=/app/data \
    DOTNET_CLI_TELEMETRY_OPTOUT=1
WORKDIR /app
# The image's non-root user
USER $APP_UID
CMD ["dotnet", "/app/Durable.dll"]
