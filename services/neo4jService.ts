import type { Driver, Session } from 'neo4j-driver';
import { GraphNode, GraphLink, NodeType, Logger } from '../types';

// Access global neo4j instance if loaded via script tag
declare global {
  interface Window {
    neo4j: any;
  }
}

let driver: Driver | null = null;

export const disconnectNeo4j = async () => {
    if (driver) {
        await driver.close();
        driver = null;
    }
};

export const connectToNeo4j = async (uri: string, user: string, pass: string): Promise<boolean> => {
    try {
        await disconnectNeo4j();
        
        let neo4j = window.neo4j;

        if (!neo4j) {
            // Fallback to dynamic import if not on window (though index.html should load it)
            // This handles the case where the shim in importmap is used but window.neo4j isn't ready or shim imports it differently
            const imported = await import('neo4j-driver');
            neo4j = imported.default || imported;
        }

        if (!neo4j || !neo4j.driver) {
             throw new Error("Neo4j driver not found. Ensure the library is loaded.");
        }

        const driverConstructor = neo4j.driver;
        const auth = neo4j.auth;

        driver = driverConstructor(uri, auth.basic(user, pass));
        
        if (driver) {
            const serverInfo = await driver.getServerInfo();
            console.log('Connected to Neo4j:', serverInfo);
            return true;
        }
        return false;
    } catch (error: any) {
        console.error('Neo4j Connection Failed:', error);
        throw new Error(error.message || "Failed to connect to Neo4j");
    }
};

export const isNeo4jConnected = () => !!driver;

export const syncGraphToNeo4j = async (nodes: GraphNode[], links: GraphLink[], logger?: Logger) => {
    if (!driver) {
        if (logger) logger("Skipping Neo4j sync: Not connected.", 'warning');
        return;
    }

    const session: Session = driver.session();
    const startTime = performance.now();
    if (logger) logger("Starting sync to Neo4j Aura...", 'info');

    try {
        // Prepare data for batch insertion
        const docNodes = nodes.filter(n => n.type === NodeType.DOCUMENT).map(n => ({ id: n.id, title: n.label, content: n.content }));
        const sectionNodes = nodes.filter(n => n.type === NodeType.SECTION).map(n => ({ id: n.id, title: n.label, content: n.content }));
        const chunkNodes = nodes.filter(n => n.type === NodeType.CHUNK).map(n => ({ id: n.id, label: n.label, content: n.content }));

        const relationships = links.map(l => ({
            source: typeof l.source === 'object' ? (l.source as GraphNode).id : l.source,
            target: typeof l.target === 'object' ? (l.target as GraphNode).id : l.target,
            type: determineRelType(nodes, l)
        }));

        // 1. Create Documents
        if (docNodes.length > 0) {
            await session.run(`
                UNWIND $batch AS row
                MERGE (d:Document {id: row.id})
                SET d.title = row.title, d.content = row.content, d.updatedAt = datetime()
            `, { batch: docNodes });
        }

        // 2. Create Sections
        if (sectionNodes.length > 0) {
            await session.run(`
                UNWIND $batch AS row
                MERGE (s:Section {id: row.id})
                SET s.title = row.title, s.content = row.content
            `, { batch: sectionNodes });
        }

        // 3. Create Chunks
        if (chunkNodes.length > 0) {
            await session.run(`
                UNWIND $batch AS row
                MERGE (c:Chunk {id: row.id})
                SET c.label = row.label, c.content = row.content
            `, { batch: chunkNodes });
        }

        // 4. Create Relationships
        const relsByType: Record<string, any[]> = {};
        relationships.forEach(r => {
            if (!relsByType[r.type]) relsByType[r.type] = [];
            relsByType[r.type].push(r);
        });

        for (const [relType, batch] of Object.entries(relsByType)) {
            await session.run(`
                UNWIND $batch AS row
                MATCH (a {id: row.source})
                MATCH (b {id: row.target})
                MERGE (a)-[r:${relType}]->(b)
            `, { batch });
        }

        const duration = ((performance.now() - startTime) / 1000).toFixed(2);
        if (logger) logger(`Successfully synced graph to Neo4j in ${duration}s`, 'success');

    } catch (error: any) {
        console.error("Neo4j Sync Error:", error);
        if (logger) logger(`Neo4j Sync Failed: ${error.message}`, 'warning');
    } finally {
        await session.close();
    }
};

const determineRelType = (nodes: GraphNode[], link: any): string => {
    // Helper to resolve link source/target to string IDs
    const sourceId = typeof link.source === 'object' ? link.source.id : link.source;
    const sourceNode = nodes.find(n => n.id === sourceId);
    
    if (sourceNode?.type === NodeType.DOCUMENT) return "HAS_SECTION";
    if (sourceNode?.type === NodeType.SECTION) return "HAS_CHUNK";
    return "RELATED_TO";
};