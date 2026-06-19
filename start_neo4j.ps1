# start_neo4j.ps1
$ContainerName = "neo4j-kg-rag"
$Password = "password123"

Write-Host "Trying to start container..."
docker start $ContainerName 2>$null

if ($LASTEXITCODE -ne 0) {
    Write-Host "Creating new container..."
    docker run -d --name $ContainerName -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH="neo4j/$Password" -v neo4j-kg-rag-data:/data neo4j:5.18
}

Write-Host "Neo4j container started."
