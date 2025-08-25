'use client'

import React, { useState, useEffect } from 'react'
import { Brain, Cpu, Database, FileText, Sparkles, Zap, Layers, Network, ChevronRight, ChevronLeft } from 'lucide-react'
import { Card } from '@/components/ui/card'

interface ProcessingStep {
  id: string
  name: string
  status: 'pending' | 'active' | 'complete' | 'error'
  progress: number
  icon: React.ReactNode
  description: string
  duration?: number
}

interface ProcessingSidebarProps {
  isVisible: boolean
  currentStep?: string
  progress?: number
  isProcessing?: boolean
}

export default function ProcessingSidebar({ 
  isVisible, 
  currentStep = '',
  progress = 0,
  isProcessing = false
}: ProcessingSidebarProps) {
  const [isCollapsed, setIsCollapsed] = useState(false)
  const [steps, setSteps] = useState<ProcessingStep[]>([
    {
      id: 'parsing',
      name: 'Document Parsing',
      status: 'pending',
      progress: 0,
      icon: <FileText className="h-4 w-4" />,
      description: 'Analyzing structure',
      duration: 2000
    },
    {
      id: 'chunking',
      name: 'Smart Chunking',
      status: 'pending',
      progress: 0,
      icon: <Layers className="h-4 w-4" />,
      description: 'Segmenting content',
      duration: 3000
    },
    {
      id: 'neural',
      name: 'AI Processing',
      status: 'pending',
      progress: 0,
      icon: <Brain className="h-4 w-4" />,
      description: 'LangExtract analysis',
      duration: 8000
    },
    {
      id: 'extraction',
      name: 'Data Extraction',
      status: 'pending',
      progress: 0,
      icon: <Cpu className="h-4 w-4" />,
      description: 'Extracting insights',
      duration: 4000
    },
    {
      id: 'synthesis',
      name: 'Response Gen',
      status: 'pending',
      progress: 0,
      icon: <Sparkles className="h-4 w-4" />,
      description: 'Generating response',
      duration: 2000
    }
  ])

  const [neuralActivity, setNeuralActivity] = useState<{x: number, y: number, id: number}[]>([])

  useEffect(() => {
    if (!isVisible || !isProcessing) return

    // Update steps based on currentStep
    const stepMap: { [key: string]: string } = {
      'parsing documents': 'parsing',
      'finding relevant chunks': 'chunking',
      'processing with langextract': 'neural',
      'langextract': 'neural',
      'extraction processing': 'extraction',
      'generating response': 'synthesis'
    }

    const activeStepId = stepMap[currentStep.toLowerCase()] || 'parsing'
    
    setSteps(prev => prev.map(step => {
      const stepIndex = prev.findIndex(s => s.id === step.id)
      const activeIndex = prev.findIndex(s => s.id === activeStepId)
      
      if (stepIndex < activeIndex) {
        return { ...step, status: 'complete', progress: 100 }
      } else if (stepIndex === activeIndex) {
        return { ...step, status: 'active', progress: Math.min(progress, 95) }
      } else {
        return { ...step, status: 'pending', progress: 0 }
      }
    }))
  }, [currentStep, progress, isVisible, isProcessing])

  // Neural activity animation
  useEffect(() => {
    if (!isVisible || !isProcessing) return

    const interval = setInterval(() => {
      setNeuralActivity(prev => {
        const newActivity = Array.from({ length: 4 }, (_, i) => ({
          x: Math.random() * 120,
          y: Math.random() * 80,
          id: Date.now() + i
        }))
        return newActivity
      })
    }, 1200)

    return () => clearInterval(interval)
  }, [isVisible, isProcessing])

  if (!isVisible) return null

  return (
    <div className={`fixed right-0 top-0 h-full z-40 transition-all duration-300 ${
      isCollapsed ? 'w-16' : 'w-80'
    }`}>
      <div className="h-full bg-white/10 backdrop-blur-xl border-l border-white/20 shadow-2xl flex flex-col">
        
        {/* Header */}
        <div className="p-4 border-b border-white/10 bg-gradient-to-r from-purple-500/20 to-blue-500/20">
          <div className="flex items-center justify-between">
            {!isCollapsed && (
              <div className="flex items-center gap-2">
                <div className="relative">
                  <Brain className="h-5 w-5 text-purple-300" />
                  {isProcessing && (
                    <div className="absolute -inset-1 bg-purple-400 rounded-full opacity-30 animate-ping"></div>
                  )}
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-white">AI Pipeline</h3>
                  <p className="text-xs text-purple-200">Real-time processing</p>
                </div>
              </div>
            )}
            <button 
              onClick={() => setIsCollapsed(!isCollapsed)}
              className="p-1 text-white/60 hover:text-white transition-colors"
            >
              {isCollapsed ? <ChevronLeft className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {/* Neural Network Visualization */}
        {!isCollapsed && (
          <div className="relative h-24 bg-gradient-to-br from-indigo-900/30 to-purple-900/30 border-b border-white/10">
            <svg className="absolute inset-0 w-full h-full">
              {/* Mini Neural Network */}
              {Array.from({ length: 8 }, (_, i) => (
                <circle
                  key={i}
                  cx={30 + (i % 4) * 80}
                  cy={30 + Math.floor(i / 4) * 30}
                  r={isProcessing ? "4" : "2"}
                  fill={isProcessing ? "#8b5cf6" : "#6366f1"}
                  opacity={isProcessing ? "1" : "0.3"}
                  className="transition-all duration-300"
                >
                  {isProcessing && (
                    <animate
                      attributeName="fill-opacity"
                      values="0.3;1;0.3"
                      dur="2s"
                      repeatCount="indefinite"
                      begin={`${i * 0.2}s`}
                    />
                  )}
                </circle>
              ))}

              {/* Connection lines */}
              {isProcessing && (
                <>
                  <line x1="30" y1="30" x2="110" y2="30" stroke="#8b5cf6" strokeWidth="1" opacity="0.6">
                    <animate attributeName="stroke-opacity" values="0;1;0" dur="1.5s" repeatCount="indefinite" />
                  </line>
                  <line x1="110" y1="30" x2="190" y2="60" stroke="#06b6d4" strokeWidth="1" opacity="0.6">
                    <animate attributeName="stroke-opacity" values="0;1;0" dur="1.5s" repeatCount="indefinite" begin="0.5s" />
                  </line>
                </>
              )}
            </svg>

            {/* Floating particles */}
            {isProcessing && neuralActivity.map((particle) => (
              <div
                key={particle.id}
                className="absolute w-1 h-1 bg-gradient-to-r from-cyan-400 to-purple-400 rounded-full"
                style={{
                  left: particle.x,
                  top: particle.y,
                  animation: 'float 2s ease-in-out infinite'
                }}
              />
            ))}
          </div>
        )}

        {/* Processing Steps */}
        <div className="flex-1 overflow-y-auto p-3 space-y-2">
          {steps.map((step, index) => (
            <Card
              key={step.id}
              className={`p-3 transition-all duration-300 border ${
                step.status === 'active'
                  ? 'bg-gradient-to-r from-purple-500/20 to-blue-500/20 border-purple-400/50 shadow-md'
                  : step.status === 'complete'
                  ? 'bg-gradient-to-r from-green-500/20 to-emerald-500/20 border-green-400/50'
                  : 'bg-white/5 border-white/10'
              } ${isCollapsed ? 'p-2' : ''}`}
            >
              {isCollapsed ? (
                <div className="flex flex-col items-center gap-1">
                  <div className={`p-2 rounded-lg transition-all duration-300 ${
                    step.status === 'active'
                      ? 'bg-gradient-to-r from-purple-500 to-blue-500 text-white'
                      : step.status === 'complete'
                      ? 'bg-gradient-to-r from-green-500 to-emerald-500 text-white'
                      : 'bg-white/10 text-white/60'
                  }`}>
                    {step.status === 'complete' ? (
                      <div className="h-4 w-4 flex items-center justify-center text-xs">✓</div>
                    ) : (
                      step.icon
                    )}
                  </div>
                  <div className="w-full bg-white/10 rounded-full h-1">
                    <div
                      className={`h-full transition-all duration-300 rounded-full ${
                        step.status === 'active'
                          ? 'bg-gradient-to-r from-purple-400 to-blue-400'
                          : step.status === 'complete'
                          ? 'bg-gradient-to-r from-green-400 to-emerald-400'
                          : 'bg-white/20'
                      }`}
                      style={{ width: `${step.progress}%` }}
                    />
                  </div>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-lg transition-all duration-300 ${
                    step.status === 'active'
                      ? 'bg-gradient-to-r from-purple-500 to-blue-500 text-white animate-pulse'
                      : step.status === 'complete'
                      ? 'bg-gradient-to-r from-green-500 to-emerald-500 text-white'
                      : 'bg-white/10 text-white/60'
                  }`}>
                    {step.status === 'complete' ? (
                      <div className="h-4 w-4 flex items-center justify-center text-xs">✓</div>
                    ) : (
                      step.icon
                    )}
                  </div>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between mb-1">
                      <h4 className="text-sm font-medium text-white truncate">{step.name}</h4>
                      <span className="text-xs text-white/60 ml-2">
                        {step.status === 'complete' ? '100%' : `${Math.round(step.progress)}%`}
                      </span>
                    </div>
                    <p className="text-xs text-white/70 mb-2">{step.description}</p>
                    
                    <div className="w-full bg-white/10 rounded-full h-1.5">
                      <div
                        className={`h-full transition-all duration-300 rounded-full ${
                          step.status === 'active'
                            ? 'bg-gradient-to-r from-purple-400 to-blue-400'
                            : step.status === 'complete'
                            ? 'bg-gradient-to-r from-green-400 to-emerald-400'
                            : 'bg-white/20'
                        }`}
                        style={{ width: `${step.progress}%` }}
                      >
                        {step.status === 'active' && (
                          <div className="h-full w-full bg-gradient-to-r from-transparent via-white/30 to-transparent animate-pulse rounded-full" />
                        )}
                      </div>
                    </div>
                  </div>

                  {step.status === 'active' && (
                    <div className="flex flex-col gap-0.5">
                      <div className="w-1 h-1 bg-purple-400 rounded-full animate-bounce"></div>
                      <div className="w-1 h-1 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                      <div className="w-1 h-1 bg-cyan-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                    </div>
                  )}
                </div>
              )}

              {/* Connection line */}
              {index < steps.length - 1 && !isCollapsed && (
                <div className="absolute left-6 -bottom-2 w-0.5 h-4 bg-gradient-to-b from-white/20 to-transparent"></div>
              )}
            </Card>
          ))}
        </div>

        {/* Footer Stats */}
        {!isCollapsed && (
          <div className="p-3 border-t border-white/10 bg-gradient-to-r from-indigo-500/20 to-purple-500/20">
            <div className="flex items-center justify-between text-xs text-white/80">
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1">
                  <Network className="h-3 w-3" />
                  <span>Neural Net</span>
                </div>
                {isProcessing && (
                  <div className="flex items-center gap-1">
                    <Zap className="h-3 w-3 text-yellow-400" />
                    <span>Active</span>
                  </div>
                )}
              </div>
              <div className="text-white/60 text-xs">
                LangExtract AI
              </div>
            </div>
          </div>
        )}

        <style jsx>{`
          @keyframes float {
            0%, 100% { transform: translateY(0px); opacity: 1; }
            50% { transform: translateY(-8px); opacity: 0.7; }
          }
        `}</style>
      </div>
    </div>
  )
}