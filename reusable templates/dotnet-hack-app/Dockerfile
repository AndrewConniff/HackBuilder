FROM --platform=$BUILDPLATFORM node:22-bookworm-slim AS javascript-tests
WORKDIR /source
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY client/ client/
COPY scripts/build-client.mjs scripts/
COPY src/FbcHackApp.Web/wwwroot/js/ src/FbcHackApp.Web/wwwroot/js/
COPY tests/scenario-display.test.cjs tests/
RUN npm run build && npm test && touch /client-tests-passed

FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /source
COPY NuGet.Config .
COPY src/FbcHackApp.Web/FbcHackApp.Web.csproj src/FbcHackApp.Web/
COPY tests/FbcHackApp.Tests/FbcHackApp.Tests.csproj tests/FbcHackApp.Tests/
RUN dotnet restore tests/FbcHackApp.Tests/FbcHackApp.Tests.csproj --configfile NuGet.Config
COPY src/FbcHackApp.Web/ src/FbcHackApp.Web/
COPY tests/FbcHackApp.Tests/ tests/FbcHackApp.Tests/
COPY --from=javascript-tests /source/src/FbcHackApp.Web/wwwroot/lib/fluentui/ src/FbcHackApp.Web/wwwroot/lib/fluentui/
RUN dotnet test tests/FbcHackApp.Tests/FbcHackApp.Tests.csproj --no-restore \
    --logger "trx;LogFileName=application.trx" --results-directory /test-results \
    && grep -Eq 'executed="[1-9][0-9]*"' /test-results/application.trx \
    && grep -Eq 'passed="[1-9][0-9]*"' /test-results/application.trx
RUN dotnet publish src/FbcHackApp.Web/FbcHackApp.Web.csproj \
    --no-restore -c Release -o /app /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime
WORKDIR /app
COPY --from=build /app .
COPY --from=javascript-tests /client-tests-passed /app/client-tests-passed
USER $APP_UID
ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080
ENTRYPOINT ["dotnet", "FbcHackApp.Web.dll"]
