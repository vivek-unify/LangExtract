'use client'

import React, { useState, useEffect } from 'react'
import { Brain, Cpu, Database, FileText, Sparkles, Zap, Layers, Network } from 'lucide-react'

interface ProcessingStep {
  id: string
  name: string
  status: 'pending' | 'active' | 'complete' | 'error'
  progress: number
  icon: React.ReactNode
  description: string
  duration?: number
}

interface ProcessingVisualizationProps {
  isVisible: boolean
  currentStep?: string
  progress?: number
  onClose?: () => void
}

export default function ProcessingVisualization({ 
  isVisible, 
  currentStep = '',
  progress = 0,
  onClose 
}: ProcessingVisualizationProps) {
  const [steps, setSteps] = useState<ProcessingStep[]>([
    {
      id: 'parsing',
      name: 'Document Parsing',
      status: 'pending',
      progress: 0,
      icon: <FileText className="h-5 w-5" />,
      description: 'Analyzing document structure and content',
      duration: 2000
    },
    {
      id: 'chunking',
      name: 'Intelligent Chunking',
      status: 'pending',
      progress: 0,
      icon: <Layers className="h-5 w-5" />,
      description: 'Breaking down content into optimal segments',
      duration: 3000
    },
    {
      id: 'neural',
      name: 'Neural Processing',
      status: 'pending',
      progress: 0,
      icon: <Brain className="h-5 w-5" />,
      description: 'Running LangExtract AI analysis',
      duration: 8000
    },
    {
      id: 'extraction',
      name: 'Information Extraction',
      status: 'pending',
      progress: 0,
      icon: <Cpu className="h-5 w-5" />,
      description: 'Extracting insights with source grounding',
      duration: 4000
    },
    {
      id: 'synthesis',
      name: 'Response Synthesis',
      status: 'pending',
      progress: 0,
      icon: <Sparkles className="h-5 w-5" />,
      description: 'Generating intelligent response',
      duration: 2000
    }
  ])

  const [activeConnections, setActiveConnections] = useState<number[]>([])
  const [neuralActivity, setNeuralActivity] = useState<{x: number, y: number, id: number}[]>([])

  useEffect(() => {
    if (!isVisible) return

    // Simulate step progression based on currentStep
    const stepMap: { [key: string]: string } = {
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
  }, [currentStep, progress, isVisible])

  // Neural network animation
  useEffect(() => {
    if (!isVisible) return

    const interval = setInterval(() => {
      setActiveConnections(prev => {
        const newConnections = Array.from({ length: 3 }, () => Math.floor(Math.random() * 10))
        return newConnections
      })

      setNeuralActivity(prev => {
        const newActivity = Array.from({ length: 8 }, (_, i) => ({
          x: Math.random() * 300,
          y: Math.random() * 200,
          id: Date.now() + i
        }))
        return newActivity
      })
    }, 800)

    return () => clearInterval(interval)
  }, [isVisible])

  if (!isVisible) return null

  return (
    <div className="fixed inset-0 z-50 bg-black/20 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-4xl bg-white/10 backdrop-blur-xl rounded-3xl border border-white/20 shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-purple-500/20 to-blue-500/20 backdrop-blur-sm p-6 border-b border-white/10">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="relative">
                <Brain className="h-8 w-8 text-purple-300 animate-pulse" />
                <div className="absolute -inset-1 bg-gradient-to-r from-purple-400 to-blue-400 rounded-full opacity-30 animate-ping"></div>
              </div>
              <div>
                <h2 className="text-2xl font-bold text-white">AI Processing Pipeline</h2>
                <p className="text-purple-200 text-sm">Advanced document analysis in progress</p>
              </div>
            </div>
            <button 
              onClick={onClose}
              className="text-white/60 hover:text-white transition-colors"
            >
              ✕
            </button>
          </div>
        </div>

        {/* Neural Network Visualization */}
        <div className="relative h-48 bg-gradient-to-br from-indigo-900/30 to-purple-900/30 overflow-hidden">
          <svg className="absolute inset-0 w-full h-full">
            {/* Neural Network Nodes */}
            {Array.from({ length: 15 }, (_, i) => (
              <circle
                key={i}
                cx={50 + (i % 5) * 80}
                cy={50 + Math.floor(i / 5) * 50}
                r={activeConnections.includes(i) ? "8" : "4"}
                fill={activeConnections.includes(i) ? "#8b5cf6" : "#6366f1"}
                className="transition-all duration-300"
              >
                <animate
                  attributeName="fill-opacity"
                  values="0.3;1;0.3"
                  dur="2s"
                  repeatCount="indefinite"
                  begin={`${i * 0.2}s`}
                />
              </circle>
            ))}

            {/* Neural Connections */}
            {activeConnections.map((connection, idx) => (
              <line
                key={idx}
                x1={50 + (connection % 5) * 80}
                y1={50 + Math.floor(connection / 5) * 50}
                x2={50 + ((connection + 1) % 5) * 80}
                y2={50 + Math.floor((connection + 1) / 5) * 50}
                stroke="url(#gradient)"
                strokeWidth="2"
                opacity="0.6"
              >
                <animate
                  attributeName="stroke-opacity"
                  values="0;1;0"
                  dur="1.5s"
                  repeatCount="indefinite"
                />
              </line>
            ))}

            {/* Gradient Definition */}
            <defs>
              <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stopColor="#8b5cf6" />
                <stop offset="100%" stopColor="#06b6d4" />
              </linearGradient>
            </defs>
          </svg>

          {/* Floating Particles */}
          {neuralActivity.map((particle) => (
            <div
              key={particle.id}
              className="absolute w-2 h-2 bg-gradient-to-r from-cyan-400 to-purple-400 rounded-full animate-pulse"
              style={{
                left: particle.x,
                top: particle.y,
                animation: 'float 3s ease-in-out infinite'
              }}
            />
          ))}
        </div>

        {/* Processing Steps */}
        <div className="p-6 space-y-4">
          {steps.map((step, index) => (
            <div
              key={step.id}
              className={`relative p-4 rounded-2xl backdrop-blur-sm transition-all duration-500 border ${
                step.status === 'active'
                  ? 'bg-gradient-to-r from-purple-500/20 to-blue-500/20 border-purple-400/50 shadow-lg shadow-purple-500/20'
                  : step.status === 'complete'
                  ? 'bg-gradient-to-r from-green-500/20 to-emerald-500/20 border-green-400/50'
                  : 'bg-white/5 border-white/10'
              }`}
            >
              <div className="flex items-center gap-4">
                {/* Step Icon */}
                <div className={`p-3 rounded-xl transition-all duration-300 ${
                  step.status === 'active'
                    ? 'bg-gradient-to-r from-purple-500 to-blue-500 text-white animate-pulse'
                    : step.status === 'complete'
                    ? 'bg-gradient-to-r from-green-500 to-emerald-500 text-white'
                    : 'bg-white/10 text-white/60'
                }`}>
                  {step.status === 'complete' ? (
                    <div className="h-5 w-5 flex items-center justify-center">✓</div>
                  ) : (
                    step.icon
                  )}
                </div>

                {/* Step Info */}
                <div className="flex-1">
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="font-semibold text-white">{step.name}</h3>
                    <span className="text-sm text-white/60">
                      {step.status === 'complete' ? '100%' : `${Math.round(step.progress)}%`}
                    </span>
                  </div>
                  <p className="text-sm text-white/70 mb-3">{step.description}</p>
                  
                  {/* Progress Bar */}
                  <div className="w-full bg-white/10 rounded-full h-2 overflow-hidden">
                    <div
                      className={`h-full transition-all duration-300 ${
                        step.status === 'active'
                          ? 'bg-gradient-to-r from-purple-400 to-blue-400'
                          : step.status === 'complete'
                          ? 'bg-gradient-to-r from-green-400 to-emerald-400'
                          : 'bg-white/20'
                      }`}
                      style={{ width: `${step.progress}%` }}
                    >
                      {step.status === 'active' && (
                        <div className="h-full w-full bg-gradient-to-r from-transparent via-white/30 to-transparent animate-pulse" />
                      )}
                    </div>
                  </div>
                </div>

                {/* Status Indicator */}
                {step.status === 'active' && (
                  <div className="flex items-center gap-1">
                    <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce"></div>
                    <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></div>
                    <div className="w-2 h-2 bg-cyan-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></div>
                  </div>
                )}
              </div>

              {/* Connection Line to Next Step */}
              {index < steps.length - 1 && (
                <div className="absolute left-8 -bottom-4 w-0.5 h-8 bg-gradient-to-b from-white/30 to-transparent"></div>
              )}
            </div>
          ))}
        </div>

        {/* Footer Stats */}
        <div className="bg-gradient-to-r from-indigo-500/20 to-purple-500/20 backdrop-blur-sm p-4 border-t border-white/10">
          <div className="flex items-center justify-between text-sm text-white/80">
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Network className="h-4 w-4" />
                <span>Neural Network Active</span>
              </div>
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4" />
                <span>LangExtract Processing</span>
              </div>
            </div>
            <div className="text-white/60">
              Powered by Google AI • Real-time Analysis
            </div>
          </div>
        </div>
      </div>

      <style jsx>{`
        @keyframes float {
          0%, 100% { transform: translateY(0px) rotate(0deg); }
          50% { transform: translateY(-10px) rotate(180deg); }
        }
      `}</style>
    </div>
  )
}