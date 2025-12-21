import React, { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';
import { GraphNode, GraphLink, NodeType, SearchPhase, ResultScores } from '../types';

interface GraphProps {
  nodes: GraphNode[];
  links: GraphLink[];
  highlightedIds: string[]; // Nodes involved in the current answer
  searchPhase?: SearchPhase;
  resultScores?: ResultScores;
}

// Modern Light Theme Palette
const COLORS = {
  doc: '#6366f1',     // Indigo 500
  section: '#10b981', // Emerald 500
  chunk: '#94a3b8',   // Slate 400
  highlight: '#f59e0b', // Amber 500
  link: '#cbd5e1',    // Slate 300
  hover: '#475569',    // Slate 600
  
  // Retrieval Phase Colors
  phaseSemantic: '#3b82f6', // Blue 500
  phaseKeyword: '#eab308',  // Yellow 500
  phaseHybrid: '#a855f7'    // Purple 500
};

const GraphVisualization: React.FC<GraphProps> = ({ 
  nodes, 
  links, 
  highlightedIds, 
  searchPhase = 'idle',
  resultScores = {} 
}) => {
  const svgRef = useRef<SVGSVGElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  
  // Refs to maintain D3 state across renders without causing re-renders
  const simulationRef = useRef<d3.Simulation<GraphNode, undefined> | null>(null);
  const nodeSelectionRef = useRef<d3.Selection<SVGCircleElement, GraphNode, SVGGElement, unknown> | null>(null);
  const linkSelectionRef = useRef<d3.Selection<SVGLineElement, GraphLink, SVGGElement, unknown> | null>(null);
  const labelSelectionRef = useRef<d3.Selection<SVGTextElement, GraphLink, SVGGElement, unknown> | null>(null);

  // State for custom tooltip
  const [hoveredNode, setHoveredNode] = useState<GraphNode | null>(null);
  const [tooltipPos, setTooltipPos] = useState<{x: number, y: number} | null>(null);

  // Helper functions
  const getBaseSize = (type: NodeType) => type === NodeType.DOCUMENT ? 30 : type === NodeType.SECTION ? 20 : 10;
  
  const getNodeColor = (type: NodeType) => {
      switch(type) {
          case NodeType.DOCUMENT: return COLORS.doc;
          case NodeType.SECTION: return COLORS.section;
          default: return COLORS.chunk;
      }
  };

  // 1. Initialize Graph Topology & Simulation
  useEffect(() => {
    if (!nodes.length || !svgRef.current || !containerRef.current) return;

    const width = containerRef.current.clientWidth;
    const height = containerRef.current.clientHeight;

    // Clear previous SVG content
    d3.select(svgRef.current).selectAll("*").remove();

    // Deep copy data to preserve props and allows D3 to mutate x/y
    const simulationNodes = nodes.map(d => ({ ...d }));
    const simulationLinks = links.map(d => ({ ...d }));

    // Fix the Root Node (Document) to the center
    const rootNode = simulationNodes.find(n => n.type === NodeType.DOCUMENT);
    if (rootNode) {
        rootNode.fx = width / 2;
        rootNode.fy = height / 2;
    }

    // Dynamic Radius based on screen size
    const minDim = Math.min(width, height);
    const R_SECTION = Math.max(150, minDim * 0.25);
    const R_CHUNK = Math.max(280, minDim * 0.40);

    // Setup SVG
    const svg = d3.select(svgRef.current);
    const g = svg.append("g");
    
    // Zoom Behavior
    const zoom = d3.zoom<SVGSVGElement, unknown>()
      .scaleExtent([0.1, 4])
      .on("zoom", (event) => {
        g.attr("transform", event.transform);
      });
    
    svg.call(zoom);

    // Setup Simulation
    // TUNING: High link strength + High charge prevents "spaghetti" crossing
    const simulation = d3.forceSimulation(simulationNodes)
      .force("link", d3.forceLink(simulationLinks)
        .id((d: any) => d.id)
        .distance((d) => {
          const target = d.target as GraphNode;
          // Document -> Section
          if (target.level === 1) return R_SECTION; 
          // Section -> Chunk (Keep them tight to parent)
          return (R_CHUNK - R_SECTION) * 0.7;
        })
        .strength(0.8) // High strength keeps children aligned with parents (prevents crossing)
      )
      .force("charge", d3.forceManyBody().strength(-500)) // Strong repulsion spreads the sectors
      .force("collide", d3.forceCollide().radius((d: any) => getBaseSize(d.type) + 15).iterations(2))
      .force("radial", d3.forceRadial((d: any) => {
          if (d.type === NodeType.DOCUMENT) return 0;
          if (d.type === NodeType.SECTION) return R_SECTION;
          return R_CHUNK;
      }, width/2, height/2).strength(0.6)); // Moderate radial strength allows link force to dictate angle

    // Draw Links
    const link = g.append("g")
      .attr("stroke", COLORS.link)
      .attr("stroke-opacity", 0.4) // Lower default opacity
      .selectAll("line")
      .data(simulationLinks)
      .join("line")
      .attr("stroke-width", d => Math.sqrt(d.value));

    // Draw Edge Labels (Score Text)
    // We add this layer before nodes so nodes cover text if overlapping
    const linkLabel = g.append("g")
      .attr("class", "labels")
      .selectAll("text")
      .data(simulationLinks)
      .join("text")
      .attr("text-anchor", "middle")
      .attr("dy", -5)
      .style("font-size", "10px")
      .style("font-weight", "bold")
      .style("fill", "#666")
      .style("opacity", 0) // Hidden by default
      .style("pointer-events", "none") // Let clicks pass through
      .text("");

    // Draw Nodes
    const node = g.append("g")
      .attr("stroke", "#fff")
      .attr("stroke-width", 1.5)
      .selectAll("circle")
      .data(simulationNodes, (d: any) => d.id)
      .join("circle")
      .attr("r", d => getBaseSize(d.type))
      .attr("fill", d => getNodeColor(d.type))
      .call(d3.drag<SVGCircleElement, GraphNode>()
          .on("start", dragstarted)
          .on("drag", dragged)
          .on("end", dragended) as any
      );
    
    // Store selections for the highlighting effect
    linkSelectionRef.current = link as any;
    nodeSelectionRef.current = node as any;
    labelSelectionRef.current = linkLabel as any;

    // Simulation Tick
    simulation.on("tick", () => {
      link
        .attr("x1", (d: any) => d.source.x)
        .attr("y1", (d: any) => d.source.y)
        .attr("x2", (d: any) => d.target.x)
        .attr("y2", (d: any) => d.target.y);

      node
        .attr("cx", (d: any) => d.x)
        .attr("cy", (d: any) => d.y);

      linkLabel
        .attr("x", (d: any) => (d.source.x + d.target.x) / 2)
        .attr("y", (d: any) => (d.source.y + d.target.y) / 2);
    });

    simulationRef.current = simulation;

    // Drag Interaction
    function dragstarted(event: any, d: any) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      d.fx = event.x;
      d.fy = event.y;
    }
    
    function dragged(event: any, d: any) {
      d.fx = event.x;
      d.fy = event.y;
    }
    
    function dragended(event: any, d: any) {
      if (!event.active) simulation.alphaTarget(0);
      d.fx = null;
      d.fy = null;
    }

    // Tooltip Listeners
    node
      .style("cursor", "pointer")
      .on("mouseover", (event, d) => {
          if (!highlightedIds.includes(d.id)) {
             d3.select(event.currentTarget)
               .transition().duration(200)
               .attr("stroke", COLORS.hover)
               .attr("stroke-width", 3);
          }
          setHoveredNode(d);
          const [x, y] = d3.pointer(event, containerRef.current);
          setTooltipPos({ x, y });
      })
      .on("mousemove", (event) => {
         const [x, y] = d3.pointer(event, containerRef.current);
         setTooltipPos({ x, y });
      })
      .on("mouseout", (event, d) => {
          if (!highlightedIds.includes(d.id)) {
             d3.select(event.currentTarget)
               .transition().duration(200)
               .attr("stroke", "#fff")
               .attr("stroke-width", 1.5);
          }
          setHoveredNode(null);
          setTooltipPos(null);
      });

    return () => {
      simulation.stop();
    };
  }, [nodes, links]);


  // 2. Handle Highlights, Scores & Animation
  useEffect(() => {
    if (!nodeSelectionRef.current || !linkSelectionRef.current || !labelSelectionRef.current) return;

    const node = nodeSelectionRef.current;
    const link = linkSelectionRef.current;
    const label = labelSelectionRef.current;

    node.interrupt();
    link.interrupt();
    label.interrupt();

    const hasHighlight = highlightedIds.length > 0;
    const isRetrievalPhase = searchPhase !== 'idle';

    const isHighlightedLink = (d: any) => {
        if (!hasHighlight) return false;
        const sId = d.source.id || d.source;
        const tId = d.target.id || d.target;
        return highlightedIds.includes(sId) && highlightedIds.includes(tId);
    };
    
    // -- LABEL VISUALIZATION LOGIC --
    label.transition().duration(300)
        .style("opacity", (d: any) => {
            if (!isRetrievalPhase) return 0;
            // Only show label if target is a chunk in resultScores
            const tId = d.target.id || d.target;
            return resultScores[tId] ? 1 : 0;
        })
        .style("fill", () => {
            if (searchPhase === 'semantic') return COLORS.phaseSemantic;
            if (searchPhase === 'keyword') return COLORS.phaseKeyword;
            return COLORS.phaseHybrid;
        })
        .text((d: any) => {
            if (!isRetrievalPhase) return "";
            const tId = d.target.id || d.target;
            const scores = resultScores[tId];
            if (!scores) return "";
            
            if (searchPhase === 'semantic') return `Sem: ${(scores.semantic * 100).toFixed(0)}%`;
            if (searchPhase === 'keyword') return `Key: ${(scores.keyword * 100).toFixed(0)}%`;
            return `Hyb: ${(scores.hybrid * 100).toFixed(0)}%`;
        });

    // -- LINK VISUALIZATION LOGIC --
    link.transition().duration(500)
        .attr("stroke", (d: any) => {
            // During retrieval, color edges based on phase
            if (isRetrievalPhase) {
                const tId = d.target.id || d.target;
                if (resultScores[tId]) {
                    if (searchPhase === 'semantic') return COLORS.phaseSemantic;
                    if (searchPhase === 'keyword') return COLORS.phaseKeyword;
                    return COLORS.phaseHybrid;
                }
            }
            // Standard highlighting
            return isHighlightedLink(d) ? COLORS.highlight : COLORS.link;
        })
        .attr("stroke-width", (d: any) => {
            if (isRetrievalPhase && resultScores[d.target.id || d.target]) return 2;
            return isHighlightedLink(d) ? 2.5 : Math.sqrt(d.value);
        })
        .attr("stroke-opacity", (d: any) => {
             if (isRetrievalPhase) {
                 // Dim non-result links during retrieval
                 return resultScores[d.target.id || d.target] ? 1.0 : 0.1;
             }
             if (!hasHighlight) return 0.4; // Default faint
             return isHighlightedLink(d) ? 1.0 : 0.15; // Keep non-highlighted links visible (greyish)
        });

    if (hasHighlight || isRetrievalPhase) {
        link.filter((d: any) => isHighlightedLink(d) || (isRetrievalPhase && !!resultScores[d.target.id || d.target])).raise();
        label.raise(); // Keep labels on top of lines
        node.raise(); // Keep nodes on top of everything
    }

    // -- NODE VISUALIZATION LOGIC --
    node.transition().duration(500)
        .attr("fill", (d: any) => {
            if (isRetrievalPhase && resultScores[d.id]) {
                 if (searchPhase === 'semantic') return COLORS.phaseSemantic;
                 if (searchPhase === 'keyword') return COLORS.phaseKeyword;
                 return COLORS.phaseHybrid;
            }
            return highlightedIds.includes(d.id) ? COLORS.highlight : getNodeColor(d.type);
        })
        .attr("r", (d: any) => {
            const base = getBaseSize(d.type);
            // Slightly enlarge matching chunks during retrieval
            if (isRetrievalPhase && resultScores[d.id]) return base * 1.5;
            return highlightedIds.includes(d.id) ? base * 1.3 : base;
        })
        .attr("opacity", (d: any) => {
            if (isRetrievalPhase && !resultScores[d.id] && d.type === NodeType.CHUNK) return 0.2;
            if (hasHighlight && !highlightedIds.includes(d.id)) return 0.2;
            return 1;
        })
        .attr("stroke", "#fff")
        .attr("stroke-width", (d: any) => highlightedIds.includes(d.id) || (isRetrievalPhase && resultScores[d.id]) ? 3 : 1.5);

    if (hasHighlight) {
        const highlightedNodes = node.filter((d: any) => highlightedIds.includes(d.id));
        
        const pulse = () => {
            highlightedNodes.transition()
                .duration(1000)
                .ease(d3.easeQuadInOut)
                .attr("r", (d: any) => getBaseSize(d.type) * 1.5)
                .attr("stroke-width", 6)
                .attr("stroke-opacity", 0.5)
                .transition()
                .duration(1000)
                .ease(d3.easeQuadInOut)
                .attr("r", (d: any) => getBaseSize(d.type) * 1.3)
                .attr("stroke-width", 3)
                .attr("stroke-opacity", 1)
                .on("end", pulse);
        };

        highlightedNodes.transition()
            .delay(500) 
            .on("start", pulse);
    }

  }, [highlightedIds, searchPhase, resultScores]);

  const getTooltipStyle = () => {
      if (!tooltipPos) return {};
      const offsetX = 20;
      const offsetY = 20;
      let left = tooltipPos.x + offsetX;
      let top = tooltipPos.y + offsetY;
      
      if (containerRef.current && left + 320 > containerRef.current.clientWidth) {
          left = tooltipPos.x - 340;
      }
      if (containerRef.current && top + 200 > containerRef.current.clientHeight) {
        top = tooltipPos.y - 150;
      }
      return { left, top };
  };

  return (
    <div ref={containerRef} className="w-full h-full relative bg-slate-50/50 overflow-hidden rounded-lg shadow-inner group border border-slate-200">
        <svg ref={svgRef} className="w-full h-full block" style={{ minHeight: '400px' }}></svg>
        
        <div className="absolute top-4 left-4 bg-white/90 p-3 rounded-xl text-xs shadow-md backdrop-blur-sm pointer-events-none select-none z-10 border border-slate-100">
            <h4 className="font-bold text-slate-700 mb-2 border-b border-slate-100 pb-1">Graph Legend</h4>
            <div className="flex items-center mb-1.5">
                <div className="w-3 h-3 rounded-full mr-2" style={{backgroundColor: COLORS.doc}}></div> 
                <span className="font-medium text-slate-600">Document (Center)</span>
            </div>
            <div className="flex items-center mb-1.5">
                <div className="w-3 h-3 rounded-full mr-2" style={{backgroundColor: COLORS.section}}></div> 
                <span className="font-medium text-slate-600">Sections (Ring 1)</span>
            </div>
            <div className="flex items-center mb-1.5">
                <div className="w-3 h-3 rounded-full mr-2" style={{backgroundColor: COLORS.chunk}}></div> 
                <span className="font-medium text-slate-600">Excerpts (Ring 2)</span>
            </div>
            
            {searchPhase === 'idle' ? (
                <div className="flex items-center">
                    <div className="w-3 h-3 rounded-full bg-amber-500 mr-2 border-2 border-white shadow-sm animate-pulse"></div> 
                    <span className="font-bold text-slate-800">Relevant Match</span>
                </div>
            ) : (
                <div className="mt-2 pt-2 border-t border-slate-100">
                    <h5 className="font-bold text-slate-700 mb-1">Retrieval Phase</h5>
                    <div className={`flex items-center mb-1 ${searchPhase === 'semantic' ? 'opacity-100' : 'opacity-40'}`}>
                        <div className="w-2 h-2 rounded-full bg-blue-500 mr-2"></div> 
                        <span className="font-medium text-blue-600">Semantic Search</span>
                    </div>
                    <div className={`flex items-center mb-1 ${searchPhase === 'keyword' ? 'opacity-100' : 'opacity-40'}`}>
                        <div className="w-2 h-2 rounded-full bg-yellow-500 mr-2"></div> 
                        <span className="font-medium text-yellow-600">Keyword Search</span>
                    </div>
                    <div className={`flex items-center mb-1 ${searchPhase === 'hybrid' ? 'opacity-100' : 'opacity-40'}`}>
                        <div className="w-2 h-2 rounded-full bg-purple-500 mr-2"></div> 
                        <span className="font-medium text-purple-600">Hybrid Fusion</span>
                    </div>
                </div>
            )}
        </div>

        {hoveredNode && tooltipPos && (
          <div 
            className="absolute z-50 w-80 bg-white/95 backdrop-blur-md rounded-xl shadow-xl border border-slate-100 p-4 pointer-events-none transition-opacity duration-150 animate-in fade-in zoom-in-95"
            style={getTooltipStyle()}
          >
            <div className="flex items-start justify-between mb-2">
                <span className={`text-[10px] font-bold uppercase tracking-wider px-2 py-0.5 rounded-full border mt-0.5 ${
                    hoveredNode.type === NodeType.DOCUMENT ? 'bg-indigo-50 text-indigo-700 border-indigo-100' :
                    hoveredNode.type === NodeType.SECTION ? 'bg-emerald-50 text-emerald-700 border-emerald-100' : 'bg-slate-50 text-slate-700 border-slate-200'
                }`}>
                    {hoveredNode.type}
                </span>
                {resultScores[hoveredNode.id] && (
                    <div className="flex flex-col items-end gap-1">
                        <span className="text-[10px] font-bold text-purple-600 bg-purple-50 border border-purple-100 px-2 py-0.5 rounded-full">
                            Hybrid: {(resultScores[hoveredNode.id].hybrid * 100).toFixed(1)}
                        </span>
                        <div className="flex gap-1">
                             <span className="text-[9px] font-medium text-blue-600 bg-blue-50 border border-blue-100 px-1.5 rounded">
                                Sem: {(resultScores[hoveredNode.id].semantic * 100).toFixed(0)}%
                            </span>
                            <span className="text-[9px] font-medium text-yellow-600 bg-yellow-50 border border-yellow-100 px-1.5 rounded">
                                Key: {(resultScores[hoveredNode.id].keyword * 100).toFixed(0)}%
                            </span>
                        </div>
                    </div>
                )}
            </div>
            <h4 className="font-bold text-slate-800 text-sm mb-2 leading-tight">
                {hoveredNode.label}
            </h4>
            <div className="text-xs text-slate-500 leading-relaxed max-h-48 overflow-hidden relative font-medium">
                 <p className="line-clamp-6">{hoveredNode.content}</p>
            </div>
          </div>
        )}
    </div>
  );
};

export default GraphVisualization;