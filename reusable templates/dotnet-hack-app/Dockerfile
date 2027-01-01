FROM --platform=$BUILDPLATFORM node:22-bookworm-slim AS client-build
WORKDIR /source
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY client/ client/
COPY scripts/build-client.mjs scripts/
COPY src/FbcHackApp.Web/wwwroot/js/ src/FbcHackApp.Web/wwwroot/js/
RUN npm run build

FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /source
COPY NuGet.Config .
COPY src/FbcHackApp.Web/FbcHackApp.Web.csproj src/FbcHackApp.Web/
RUN dotnet restore src/FbcHackApp.Web/FbcHackApp.Web.csproj --configfile NuGet.Config
COPY src/FbcHackApp.Web/ src/FbcHackApp.Web/
COPY --from=client-build /source/src/FbcHackApp.Web/wwwroot/lib/fluentui/ src/FbcHackApp.Web/wwwroot/lib/fluentui/
RUN dotnet publish src/FbcHackApp.Web/FbcHackApp.Web.csproj \
    --no-restore -c Release -o /app /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime
WORKDIR /app
COPY --from=build /app .
USER $APP_UID
ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "FbcHackApp.Web.dll"]
