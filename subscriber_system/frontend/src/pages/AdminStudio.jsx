import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { Editor } from '@tinymce/tinymce-react';
import { sanitizeHTML, getCSRFToken } from '../utils/sanitize';
import { validateImageFile } from '../utils/fileValidation';
import { apiRequest, getErrorMessage, logError } from '../utils/errorHandler';
import AutoSummary from '../components/AutoSummary';

export default function AdminStudio() {
  const navigate = useNavigate();
  const [loggedIn, setLoggedIn] = useState(false);
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [coverImage, setCoverImage] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [articles, setArticles] = useState([]);
  const [stats, setStats] = useState({ subscribers: 0, articles: 0 });
  const [activeTab, setActiveTab] = useState('write');
  const editorRef = useRef(null);

  useEffect(() => {
    const token = localStorage.getItem('admin_token');
    if (token) {
      setLoggedIn(true);
      fetchData();
    } else {
      navigate('/login');
    }
  }, [navigate]);

  const fetchData = async () => {
    try {
      const [articlesRes, statsRes] = await Promise.all([
        apiRequest(`${import.meta.env.VITE_API_URL}/articles`),
        apiRequest(`${import.meta.env.VITE_API_URL}/stats`)
      ]);
      setArticles(articlesRes.articles || []);
      setStats(statsRes);
    } catch (error) {
      logError(error, { action: 'fetchData' });
      setMessage(`❌ ${getErrorMessage(error)}`);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('admin_token');
    navigate('/login');
  };

  const handlePublish = async () => {
    if (!title.trim() || !content.trim()) {
      setMessage('❌ Title and content are required');
      return;
    }
    
    setLoading(true);
    try {
      const formData = new URLSearchParams({ 
        title, 
        content_html: sanitizeHTML(content),
        cover_image: coverImage,
        csrf_token: getCSRFToken()
      });
      
      const res = await apiRequest(`${import.meta.env.VITE_API_URL}/articles`, {
        method: 'POST',
        body: formData,
        headers: {
          'admin-secret': localStorage.getItem('admin_token') || 'super_secure_password_123',
          'X-CSRF-Token': getCSRFToken()
        }
      });

      setMessage(`✅ ${res.message}`);
      setTitle('');
      setContent('');
      setCoverImage('');
      fetchData();
    } catch (error) {
      logError(error, { action: 'publishArticle', title });
      setMessage(`❌ ${getErrorMessage(error)}`);
    } finally {
      setLoading(false);
    }
  };

  if (!loggedIn) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin w-8 h-8 border-2 border-blue-600 border-t-transparent rounded-full"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-gray-900 to-slate-800 text-white">
      {/* Header */}
      <div className="bg-gray-800/50 backdrop-blur-sm border-b border-gray-700/30 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-6">
              <h1 className="text-2xl font-bold text-[#5afad6] flex items-center gap-2">
                Studio
              </h1>
              
              <div className="flex bg-gray-700/50 rounded-lg p-1">
                <button
                  onClick={() => setActiveTab('write')}
                  className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 ${
                    activeTab === 'write' ? 'bg-[#5afad6] text-gray-900' : 'text-gray-300 hover:text-white'
                  }`}
                >
                  ✍️ Write
                </button>
                <button
                  onClick={() => setActiveTab('preview')}
                  className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 ${
                    activeTab === 'preview' ? 'bg-[#5afad6] text-gray-900' : 'text-gray-300 hover:text-white'
                  }`}
                >
                  👁️ Preview
                </button>
                <button
                  onClick={() => setActiveTab('articles')}
                  className={`px-4 py-2 rounded-md text-sm font-medium transition-all duration-200 ${
                    activeTab === 'articles' ? 'bg-[#5afad6] text-gray-900' : 'text-gray-300 hover:text-white'
                  }`}
                >
                  📚 Articles ({articles.length})
                </button>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="text-sm text-gray-400">
                📊 {stats.subscribers} subscribers • {stats.articles} articles
              </div>
              <button
                onClick={handleLogout}
                className="text-gray-400 hover:text-red-400 transition-colors duration-200"
              >
                🚪 Logout
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-6 py-8">
        {activeTab === 'write' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 space-y-6">
              {/* Title */}
              <input
                type="text"
                placeholder="Article Title..."
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full bg-gray-800/50 border border-gray-700 rounded-lg px-4 py-3 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-[#5afad6] focus:border-transparent transition-all duration-200 text-xl font-semibold"
              />

              {/* Cover Image */}
              <div className="space-y-3">
                <label className="block text-sm font-medium text-[#5afad6]">📸 Cover Image</label>
                
                <div 
                  className="border-2 border-dashed border-gray-600 rounded-lg p-6 text-center hover:border-[#5afad6] transition-colors cursor-pointer"
                  onClick={() => {
                    const input = document.createElement('input');
                    input.type = 'file';
                    input.accept = 'image/*';
                    input.onchange = async (e) => {
                      const file = e.target.files[0];
                      if (file) {
                        const validation = validateImageFile(file);
                        if (!validation.isValid) {
                          setMessage(`❌ ${validation.errors.join(' ')}`);
                          return;
                        }
                        
                        const formData = new FormData();
                        formData.append('file', file);
                        formData.append('csrf_token', getCSRFToken());
                        try {
                          const res = await fetch(`${import.meta.env.VITE_API_URL}/upload`, {
                            method: 'POST',
                            body: formData,
                            headers: {
                              'X-CSRF-Token': getCSRFToken()
                            }
                          });
                          const data = await res.json();
                          setCoverImage(data.url);
                        } catch (error) {
                          setMessage('❌ Cover image upload failed');
                        }
                      }
                    };
                    input.click();
                  }}
                >
                  {coverImage ? (
                    <div className="relative">
                      <img src={coverImage} alt="Cover" className="w-full h-48 object-cover rounded-lg" />
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setCoverImage('');
                        }}
                        className="absolute top-2 right-2 bg-red-600 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm hover:bg-red-700"
                      >
                        ×
                      </button>
                    </div>
                  ) : (
                    <div className="text-gray-400">
                      <div className="text-4xl mb-2">📸</div>
                      <div>Drop image here or click to upload</div>
                      <div className="text-sm mt-1">Supports JPG, PNG, GIF</div>
                    </div>
                  )}
                </div>
                
                <input
                  type="url"
                  placeholder="Or paste image URL..."
                  value={coverImage}
                  onChange={(e) => setCoverImage(e.target.value)}
                  className="w-full bg-gray-800/50 border border-gray-700 rounded-lg px-4 py-2 text-white placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-[#5afad6] focus:border-transparent transition-all duration-200 text-sm"
                />
              </div>

              {/* Editor */}
              <div className="bg-gray-800/30 rounded-xl border border-gray-700/50">
                <Editor
                  apiKey="9e33v89bkt1dauvlenr0kbl6xt0pebyz2qir2vrq7toyrd5u"
                  ref={editorRef}
                  value={content}
                  onEditorChange={setContent}
                  init={{
                    height: 400,
                    menubar: false,
                    plugins: [
                      'anchor', 'autolink', 'charmap', 'codesample', 'emoticons', 'link', 'lists', 'media', 'searchreplace', 'table', 'visualblocks', 'wordcount'
                    ],
                    toolbar: 'undo redo | blocks fontsize | bold italic underline strikethrough | link media table | numlist bullist indent outdent | emoticons charmap | removeformat',
                    content_style: 'body { font-family: Inter, sans-serif; font-size: 16px; line-height: 1.6; padding: 20px; }',
                    skin: 'oxide-dark',
                    content_css: 'dark'
                  }}
                />
              </div>
            </div>

            {/* Sidebar */}
            <div className="space-y-6">
              {/* AI Summary Preview */}
              {(title.trim() || content.trim()) && (
                <div className="bg-gray-800/50 rounded-xl border border-gray-700/30 overflow-hidden">
                  <AutoSummary 
                    article={{ title, content_html: content }}
                    className="bg-transparent border-0"
                  />
                </div>
              )}
              
              <div className="bg-gray-800/50 rounded-xl p-6 border border-gray-700/30">
                <h3 className="text-lg font-semibold text-[#5afad6] mb-4">📤 Publish</h3>
                
                <button
                  onClick={handlePublish}
                  disabled={loading || !title.trim() || !content.trim()}
                  className="w-full bg-gradient-to-r from-[#00ffc8] to-[#00d4aa] text-gray-900 font-semibold py-3 px-6 rounded-lg hover:shadow-lg transform hover:scale-[1.02] transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed mb-4"
                >
                  {loading ? 'Publishing...' : 'Publish & Send'}
                </button>
                
                <div className="text-sm text-gray-400 space-y-2">
                  <div>Will send to {stats.subscribers} subscribers</div>
                  <div className="text-xs">✨ AI summaries will be auto-generated</div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === 'preview' && (
          <div className="max-w-4xl mx-auto">
            <div className="bg-white rounded-xl border border-gray-300 overflow-hidden shadow-2xl">
              <div className="p-8 text-center">
                <div className="mb-8">
                  <h1 className="text-[#00C39A] text-2xl font-bold mb-2">🚀 TechNova Digest</h1>
                  <div className="text-gray-500 text-sm">{new Date().toLocaleDateString()}</div>
                </div>
                
                <h2 className="text-gray-900 text-4xl font-bold mb-6 leading-tight">
                  {title || 'Untitled Article'}
                </h2>
                
                {coverImage && (
                  <div className="mb-8">
                    <img 
                      src={coverImage} 
                      alt="Cover"
                      className="w-full h-auto max-h-[400px] object-cover rounded-lg shadow-lg mx-auto"
                    />
                  </div>
                )}
              </div>
              
              <div className="px-8 pb-8">
                <div 
                  className="prose prose-lg max-w-none"
                  style={{
                    fontFamily: 'Inter, Georgia, serif',
                    fontSize: '18px',
                    lineHeight: '1.8',
                    color: '#374151'
                  }}
                  dangerouslySetInnerHTML={{ __html: content || '<p>Start writing your article...</p>' }}
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === 'articles' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-[#5afad6]">📚 Articles Management</h2>

            <div className="grid gap-6">
              {articles.length === 0 ? (
                <div className="text-center py-12 text-gray-400">
                  <div className="text-6xl mb-4">📝</div>
                  <div className="text-xl mb-2">No articles yet</div>
                  <div>Start writing your first article!</div>
                </div>
              ) : (
                articles.map((article, index) => (
                  <div key={index} className="bg-gray-800/50 rounded-xl p-6 border border-gray-700/30 hover:border-[#5afad6]/30 transition-all duration-200">
                    <div className="flex justify-between items-start mb-4">
                      <div className="flex-1">
                        <h3 className="text-xl font-semibold text-white mb-2">{article.title}</h3>
                        <div className="text-gray-400 text-sm flex items-center gap-4">
                          <span>📅 {new Date(article.created_at).toLocaleDateString()}</span>
                          <span className={`px-2 py-1 rounded-full text-xs ${
                            article.sent ? 'bg-green-900/30 text-green-400' : 'bg-yellow-900/30 text-yellow-400'
                          }`}>
                            {article.sent ? '✅ Sent' : '📝 Draft'}
                          </span>
                        </div>
                      </div>
                      
                      <div className="flex gap-2">
                        <button
                          onClick={() => {
                            setTitle(article.title);
                            setContent(article.content_html);
                            setCoverImage(article.cover_image || '');
                            setActiveTab('write');
                          }}
                          className="bg-blue-600 text-white px-3 py-1 rounded text-sm hover:bg-blue-700 transition-colors"
                        >
                          ✏️ Edit
                        </button>
                      </div>
                    </div>
                    
                    <div 
                      className="text-gray-300 text-sm line-clamp-3"
                      dangerouslySetInnerHTML={{ 
                        __html: article.content?.substring(0, 200) + '...' || 'No content'
                      }}
                    />
                  </div>
                ))
              )}
            </div>
          </div>
        )}
      </div>

      {message && (
        <div className="fixed bottom-6 right-6 z-50">
          <div className={`px-6 py-4 rounded-lg shadow-lg border backdrop-blur-sm ${
            message.includes('✅') 
              ? 'bg-green-900/90 border-green-700 text-green-100' 
              : 'bg-red-900/90 border-red-700 text-red-100'
          }`}>
            {message}
          </div>
        </div>
      )}
    </div>
  );
}
