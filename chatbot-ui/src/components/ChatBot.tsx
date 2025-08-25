'use client'

import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card } from '@/components/ui/card'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Send, Bot, User, Upload, Trash2, Link, Sparkles, FileText, Zap, Heart, Paperclip, Cloud } from 'lucide-react'
import ProcessingSidebar from './ProcessingSidebar'

interface Message {
  id: string
  content: string
  role: 'user' | 'assistant'
  timestamp: Date
}

export default function ChatBot() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [mounted, setMounted] = useState(false)
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([])
  const [driveUrl, setDriveUrl] = useState('')
  const [showDriveInput, setShowDriveInput] = useState(false)
  const [showProcessing, setShowProcessing] = useState(false)
  const [processingStep, setProcessingStep] = useState('')
  const [processingProgress, setProcessingProgress] = useState(0)
  const [uploadAnimation, setUploadAnimation] = useState(false)
  const [driveAnimation, setDriveAnimation] = useState(false)

  useEffect(() => {
    setMounted(true)
    setMessages([
      {
        id: '1',
        content: '👋 Hello there! I\'m your AI document analyst! ✨ \n\nI can help you explore and understand your documents with advanced AI magic. Just upload some files or share a Google Drive link, and let\'s discover insights together! 🚀\n\n💡 *Tip: I use Google\'s LangExtract for super-powered analysis!*',
        role: 'assistant',
        timestamp: new Date()
      }
    ])
  }, [])

  const handleSend = async () => {
    if (!input.trim()) return

    const userMessage: Message = {
      id: Date.now().toString(),
      content: input,
      role: 'user',
      timestamp: new Date()
    }

    setMessages(prev => [...prev, userMessage])
    setInput('')
    setIsLoading(true)
    
    // Show beautiful processing sidebar
    setShowProcessing(true)
    setProcessingStep('Document Parsing')
    setProcessingProgress(0)

    // Simulate processing steps for better UX
    const simulateProgress = () => {
      const steps = [
        { name: 'Document Parsing', duration: 1000, progress: 15 },
        { name: 'Finding Relevant Chunks', duration: 2000, progress: 35 },
        { name: 'Processing with LangExtract', duration: 6000, progress: 75 },
        { name: 'Extraction Processing', duration: 2000, progress: 90 },
        { name: 'Generating Response', duration: 1000, progress: 100 }
      ]

      let currentStep = 0
      const progressInterval = setInterval(() => {
        if (currentStep < steps.length) {
          setProcessingStep(steps[currentStep].name)
          setProcessingProgress(steps[currentStep].progress)
          currentStep++
        } else {
          clearInterval(progressInterval)
        }
      }, 2000)

      return progressInterval
    }

    const progressInterval = simulateProgress()

    try {
      // Choose endpoint based on your preference:
      // 'chat-fast' = Direct Gemini API (fast, no LangExtract)
      // 'chat-chunked' = LangExtract with source grounding (slower but more features)
      const endpoint = 'http://localhost:8000/chat-chunked'
      
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: input
        })
      })

      const data = await response.json()
      
      // Clear processing visualization but keep sidebar visible
      clearInterval(progressInterval)
      setProcessingStep('Complete')
      setProcessingProgress(100)
      
      // Hide sidebar after a brief delay
      setTimeout(() => {
        setProcessingStep('')
        setProcessingProgress(0)
      }, 2000)
      
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: data.response || 'Sorry, I encountered an error processing your request.',
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, assistantMessage])
    } catch (error) {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        content: '😔 Oops! I couldn\'t connect to my brain (the backend server). \n\nPlease make sure the server is running at http://localhost:8000 and try again! 🔧',
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      clearInterval(progressInterval)
      setIsLoading(false)
      // Keep sidebar visible for errors, just clear the processing state
      setTimeout(() => {
        setProcessingStep('')
        setProcessingProgress(0)
      }, 3000)
    }
  }

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files
    if (!files || files.length === 0) return

    setIsLoading(true)
    setShowProcessing(true)
    setProcessingStep('Parsing Documents')
    setProcessingProgress(20)
    
    const uploadedFileNames: string[] = []

    try {
      // Clear previous documents first
      await fetch('http://localhost:8000/documents/clear', {
        method: 'DELETE'
      })
      
      // Reset local state
      setUploadedFiles([])
      
      // Add a message about clearing previous documents
      const clearMessage: Message = {
        id: Date.now().toString(),
        content: '🧹 Clearing previous documents and uploading your new files... ✨',
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, clearMessage])
      for (const [index, file] of Array.from(files).entries()) {
        setProcessingStep(`Processing ${file.name}`)
        setProcessingProgress(20 + (index / files.length) * 60)
        
        const formData = new FormData()
        formData.append('file', file)

        const response = await fetch('http://localhost:8000/upload', {
          method: 'POST',
          body: formData
        })

        const data = await response.json()
        if (response.ok) {
          uploadedFileNames.push(`${file.name} (${data.file_type || 'unknown type'})`)
        } else {
          throw new Error(data.detail || 'Upload failed')
        }
      }
      
      setProcessingStep('Finalizing Upload')
      setProcessingProgress(95)

      setUploadedFiles(prev => [...prev, ...uploadedFileNames])
      
      const successMessage: Message = {
        id: Date.now().toString(),
        content: `🎉 Successfully uploaded ${uploadedFileNames.length} file(s)! \n\n${uploadedFileNames.map(name => `📄 ${name}`).join('\n')}\n\n💬 You can now ask me anything about these documents! I'm ready to help! ✨`,
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, successMessage])

    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        content: `😅 Oops! Something went wrong while uploading your files: ${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease try again! 🔄`,
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
      setProcessingStep('Upload Complete')
      setProcessingProgress(100)
      // Reset file input
      event.target.value = ''
      
      // Clear processing state after delay
      setTimeout(() => {
        setProcessingStep('')
        setProcessingProgress(0)
      }, 2000)
    }
  }

  const handleClearDocuments = async () => {
    try {
      await fetch('http://localhost:8000/documents/clear', {
        method: 'DELETE'
      })
      
      setUploadedFiles([])
      
      const clearMessage: Message = {
        id: Date.now().toString(),
        content: '✨ All clear! I\'ve removed all documents from my memory. Ready for fresh new files! 📁',
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, clearMessage])
    } catch (error) {
      console.error('Error clearing documents:', error)
    }
  }

  const handleDriveUpload = async () => {
    if (!driveUrl.trim()) return

    setIsLoading(true)
    setShowProcessing(true)
    setProcessingStep('Connecting to Google Drive')
    setProcessingProgress(10)

    try {
      setProcessingStep('Scanning Drive Content')
      setProcessingProgress(30)
      
      const response = await fetch('http://localhost:8000/upload-drive', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          drive_url: driveUrl
        })
      })

      setProcessingStep('Processing Drive Documents')
      setProcessingProgress(70)
      
      const data = await response.json()
      
      if (response.ok) {
        // Clear previous files and add new ones
        setUploadedFiles([])
        const driveFileNames = data.successful_uploads.map((upload: any) => 
          `${upload.filename} (${upload.file_type})`
        )
        setUploadedFiles(driveFileNames)
        
        setProcessingStep('Finalizing Drive Import')
        setProcessingProgress(95)

        const successMessage: Message = {
          id: Date.now().toString(),
          content: `🚀 Successfully loaded ${data.successful_uploads.length} document(s) from Google Drive! \n\n${driveFileNames.map(name => `☁️ ${name}`).join('\n')}\n\n💭 Ready to explore your Drive documents! Ask me anything! ✨`,
          role: 'assistant',
          timestamp: new Date()
        }
        setMessages(prev => [...prev, successMessage])

        // Clear drive URL and hide input
        setDriveUrl('')
        setShowDriveInput(false)
      } else {
        throw new Error(data.detail || 'Drive upload failed')
      }

    } catch (error) {
      const errorMessage: Message = {
        id: Date.now().toString(),
        content: `😔 Hmm, I had trouble accessing your Google Drive: ${error instanceof Error ? error.message : 'Unknown error'}\n\nPlease check that:\n• The Drive link is correct ✅\n• Files/folders are publicly accessible 🌐\n• Try again in a moment! 🔄`,
        role: 'assistant',
        timestamp: new Date()
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
      setProcessingStep('Drive Import Complete')
      setProcessingProgress(100)
      
      // Clear processing state after delay
      setTimeout(() => {
        setProcessingStep('')
        setProcessingProgress(0)
      }, 2000)
    }
  }

  if (!mounted) {
    return (
      <div className="flex items-center justify-center h-screen bg-gradient-to-br from-purple-50 via-blue-50 to-indigo-100">
        <div className="text-center space-y-4">
          <div className="relative">
            <Bot className="h-16 w-16 text-purple-600 mx-auto animate-pulse" />
            <Sparkles className="h-6 w-6 text-yellow-400 absolute -top-2 -right-2 animate-spin" />
          </div>
          <div className="space-y-2">
            <h2 className="text-2xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
              AI Document Analyst ✨
            </h2>
            <p className="text-purple-600 font-medium">Loading your magical document assistant...</p>
            <div className="flex justify-center space-x-1 mt-4">
              <div className="w-2 h-2 bg-purple-500 rounded-full animate-bounce"></div>
              <div className="w-2 h-2 bg-blue-500 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
              <div className="w-2 h-2 bg-indigo-500 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex h-screen bg-gradient-to-br from-purple-50 via-blue-50 to-indigo-100">
      {/* Main Chat Area */}
      <div className={`flex flex-col flex-1 transition-all duration-300 ${showProcessing ? 'mr-80' : 'mr-0'}`}>
      {/* Header */}
      <div className="border-b bg-white/80 backdrop-blur-sm p-4 shadow-sm">
        <div className="max-w-4xl mx-auto flex items-center gap-3">
          <div className="relative">
            <Bot className="h-7 w-7 text-purple-600 animate-pulse" />
            <Sparkles className="h-3 w-3 text-yellow-400 absolute -top-1 -right-1 animate-spin" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-bold bg-gradient-to-r from-purple-600 to-blue-600 bg-clip-text text-transparent">
                AI Document Analyst ✨
              </h1>
              {showProcessing && (
                <div className="flex items-center gap-1 px-2 py-1 bg-green-100 text-green-700 rounded-full text-xs">
                  <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                  <span>Live Processing</span>
                </div>
              )}
            </div>
            <p className="text-xs text-gray-500">Powered by LangExtract & Google AI</p>
          </div>
          <div className="ml-auto flex items-center gap-2">
            {uploadedFiles.length > 0 && (
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-1 px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm">
                  <FileText className="h-4 w-4" />
                  <span className="font-medium">
                    {uploadedFiles.length} file{uploadedFiles.length > 1 ? 's' : ''} 
                  </span>
                </div>
                <button 
                  onClick={handleClearDocuments}
                  disabled={isLoading}
                  className="p-2 text-red-500 hover:text-red-700 hover:bg-red-50 rounded-full transition-all duration-200"
                  title="Clear all documents"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Chat Messages */}
      <div className="flex-1 max-w-4xl mx-auto w-full p-4">
        <ScrollArea className="h-full">
          <div className="space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex gap-3 ${
                  message.role === 'user' ? 'justify-end' : 'justify-start'
                } animate-in slide-in-from-bottom-3 duration-500`}
              >
                {message.role === 'assistant' && (
                  <Avatar className="border-2 border-purple-200 shadow-md">
                    <AvatarFallback className="bg-gradient-to-br from-purple-500 to-blue-600 text-white">
                      <Bot className="h-4 w-4" />
                    </AvatarFallback>
                  </Avatar>
                )}
                <Card className={`max-w-[70%] p-4 shadow-lg transition-all duration-300 hover:shadow-xl ${
                  message.role === 'user' 
                    ? 'bg-gradient-to-br from-blue-500 to-purple-600 text-white border-0' 
                    : 'bg-white/90 backdrop-blur-sm border border-gray-200'
                }`}>
                  <p className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</p>
                  <span className="text-xs opacity-70 mt-2 block font-medium">
                    {message.timestamp.toLocaleTimeString()}
                  </span>
                </Card>
                {message.role === 'user' && (
                  <Avatar className="border-2 border-blue-200 shadow-md">
                    <AvatarFallback className="bg-gradient-to-br from-blue-500 to-purple-600 text-white">
                      <User className="h-4 w-4" />
                    </AvatarFallback>
                  </Avatar>
                )}
              </div>
            ))}
            {isLoading && !showProcessing && (
              <div className="flex gap-3 justify-start animate-in slide-in-from-bottom-3 duration-500">
                <Avatar className="border-2 border-purple-200 shadow-md">
                  <AvatarFallback className="bg-gradient-to-br from-purple-500 to-blue-600 text-white">
                    <Bot className="h-4 w-4 animate-pulse" />
                  </AvatarFallback>
                </Avatar>
                <Card className="bg-white/90 backdrop-blur-sm p-4 shadow-lg border border-gray-200">
                  <div className="flex items-center space-x-3">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-gradient-to-r from-purple-500 to-blue-600 rounded-full animate-bounce"></div>
                      <div className="w-2 h-2 bg-gradient-to-r from-purple-500 to-blue-600 rounded-full animate-bounce" style={{animationDelay: '0.1s'}}></div>
                      <div className="w-2 h-2 bg-gradient-to-r from-purple-500 to-blue-600 rounded-full animate-bounce" style={{animationDelay: '0.2s'}}></div>
                    </div>
                    <span className="text-sm text-gray-600 font-medium">AI is thinking...</span>
                    <Sparkles className="h-4 w-4 text-yellow-500 animate-spin" />
                  </div>
                </Card>
              </div>
            )}
            
            {isLoading && (
              <div className="flex gap-3 justify-start animate-in slide-in-from-bottom-3 duration-500">
                <Avatar className="border-2 border-purple-200 shadow-md">
                  <AvatarFallback className="bg-gradient-to-br from-purple-500 to-blue-600 text-white">
                    <Bot className="h-4 w-4 animate-pulse" />
                  </AvatarFallback>
                </Avatar>
                <Card className="bg-white/90 backdrop-blur-sm p-4 shadow-lg border border-gray-200">
                  <div className="flex items-center space-x-3">
                    <div className="relative">
                      <div className="w-8 h-8 border-2 border-purple-200 rounded-full"></div>
                      <div className="absolute top-0 left-0 w-8 h-8 border-2 border-purple-600 rounded-full animate-spin border-t-transparent"></div>
                    </div>
                    <div className="flex-1">
                      <div className="text-sm text-gray-700 font-medium">
                        {processingStep || 'Processing with Advanced AI'}
                      </div>
                      <div className="text-xs text-gray-500">
                        {showProcessing ? 'Live progress →' : 'Click to see live progress'}
                      </div>
                    </div>
                    <button 
                      onClick={() => setShowProcessing(!showProcessing)}
                      className={`transition-all duration-300 ${
                        showProcessing 
                          ? 'text-green-600 hover:text-green-700' 
                          : 'text-purple-600 hover:text-purple-700'
                      }`}
                    >
                      <Sparkles className="h-5 w-5" />
                    </button>
                  </div>
                  {processingProgress > 0 && (
                    <div className="mt-2 w-full bg-purple-100 rounded-full h-1.5">
                      <div 
                        className="bg-gradient-to-r from-purple-500 to-blue-600 h-1.5 rounded-full transition-all duration-300"
                        style={{ width: `${processingProgress}%` }}
                      />
                    </div>
                  )}
                </Card>
              </div>
            )}
          </div>
        </ScrollArea>
      </div>

      {/* Input Area */}
      <div className="border-t bg-white/80 backdrop-blur-sm p-4 shadow-lg">
        <div className="max-w-4xl mx-auto">
          <div className="flex gap-3 items-end">
            {/* Upload Controls */}
            <div className="flex gap-2">
              {/* File Upload */}
              <input
                type="file"
                multiple
                accept=".txt,.md,.csv,.pdf,.doc,.docx,.xlsx,.xls,.pptx,.ppt,.jpg,.jpeg,.png,.gif,.bmp,.tiff"
                onChange={handleFileUpload}
                className="hidden"
                id="file-upload"
                disabled={isLoading}
              />
              <button
                onClick={() => {
                  setUploadAnimation(true)
                  document.getElementById('file-upload')?.click()
                  setTimeout(() => setUploadAnimation(false), 600)
                }}
                disabled={isLoading}
                className={`relative p-3 rounded-xl border-2 border-purple-200 hover:border-purple-400 bg-white hover:bg-purple-50 text-purple-600 hover:text-purple-700 transition-all duration-300 hover:shadow-md ${
                  uploadAnimation ? 'animate-bounce scale-110' : ''
                } ${isLoading ? 'opacity-50' : ''}`}
                title="Upload files"
              >
                <Paperclip className={`h-5 w-5 transition-transform duration-300 ${uploadAnimation ? 'rotate-12' : ''}`} />
                {uploadAnimation && (
                  <div className="absolute -inset-1 bg-purple-400 rounded-xl opacity-30 animate-ping"></div>
                )}
              </button>

              {/* Drive Link */}
              <button
                onClick={() => {
                  setDriveAnimation(true)
                  setShowDriveInput(!showDriveInput)
                  setTimeout(() => setDriveAnimation(false), 600)
                }}
                disabled={isLoading}
                className={`relative p-3 rounded-xl border-2 border-green-200 hover:border-green-400 bg-white hover:bg-green-50 text-green-600 hover:text-green-700 transition-all duration-300 hover:shadow-md ${
                  driveAnimation ? 'animate-pulse scale-110' : ''
                } ${showDriveInput ? 'bg-green-100 border-green-400' : ''} ${isLoading ? 'opacity-50' : ''}`}
                title="Google Drive link"
              >
                <Cloud className={`h-5 w-5 transition-transform duration-300 ${driveAnimation ? 'scale-125' : ''}`} />
                {driveAnimation && (
                  <div className="absolute -inset-1 bg-green-400 rounded-xl opacity-30 animate-ping"></div>
                )}
              </button>
            </div>

            {/* Main Input */}
            <div className="relative flex-1">
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyPress}
                placeholder="✨ Ask me anything about your documents... I'm here to help! 💭"
                className="pl-4 pr-12 py-3 border-2 border-purple-200 focus:border-purple-500 focus:ring-purple-500 rounded-xl shadow-sm transition-all duration-300 focus:shadow-md"
                disabled={isLoading}
              />
              <Sparkles className="absolute right-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-purple-400" />
            </div>

            {/* Send Button */}
            <Button 
              onClick={handleSend} 
              disabled={!input.trim() || isLoading}
              className="px-6 py-3 bg-gradient-to-r from-purple-500 to-blue-600 text-white hover:from-purple-600 hover:to-blue-700 shadow-lg transition-all duration-300 hover:shadow-xl hover:scale-105 rounded-xl border-0"
            >
              <Send className="h-4 w-4 mr-2" />
              Send ✨
            </Button>
          </div>

          {/* Drive Input Section */}
          {showDriveInput && (
            <div className="mt-3 p-4 bg-gradient-to-r from-green-50 to-teal-50 rounded-xl border border-green-200 shadow-inner animate-in slide-in-from-top-5 duration-300">
              <div className="flex gap-2">
                <Input
                  value={driveUrl}
                  onChange={(e) => setDriveUrl(e.target.value)}
                  placeholder="✨ Paste your Google Drive link here (files or folders work!)..."
                  className="flex-1 border-green-300 focus:border-green-500 focus:ring-green-500"
                  disabled={isLoading}
                />
                <Button 
                  onClick={handleDriveUpload}
                  disabled={!driveUrl.trim() || isLoading}
                  size="sm"
                  className="bg-gradient-to-r from-green-500 to-teal-600 text-white hover:from-green-600 hover:to-teal-700 shadow-md transition-all duration-300 hover:shadow-lg"
                >
                  <Zap className="h-4 w-4 mr-1" />
                  Load ⚡
                </Button>
                <Button 
                  variant="outline"
                  onClick={() => {setShowDriveInput(false); setDriveUrl('')}}
                  size="sm"
                  className="hover:bg-gray-100 transition-colors duration-200"
                >
                  Cancel
                </Button>
              </div>
              <div className="flex items-center gap-2 mt-2">
                <Heart className="h-3 w-3 text-green-600" />
                <p className="text-xs text-green-700">
                  I can read Drive files & folders! Just make sure they're publicly accessible ☁️
                </p>
              </div>
            </div>
          )}

          <div className="mt-2">
            <p className="text-xs text-gray-500 text-center">
              💡 Powered by Google's LangExtract AI • Press Enter to send
            </p>
          </div>
        </div>
      </div>
      </div>

      {/* Beautiful Processing Sidebar */}
      <ProcessingSidebar
        isVisible={showProcessing}
        currentStep={processingStep}
        progress={processingProgress}
        isProcessing={isLoading}
      />
    </div>
  )
}