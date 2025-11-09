import React, { useState, useEffect } from 'react';
import axios from 'axios';

export default function Admin({ setCurrentPage }) {
  const [title, setTitle] = useState('');
  const [content, setContent] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({ subscribers: 0, articles: 0 });

  useEffect(() => {
    // Check if admin is logged in
    const adminSecret = sessionStorage.getItem('adminSecret');
    if (!adminSecret) {
      setCurrentPage('adminLogin');
      return;
    }
    fetchStats();
  }, [setCurrentPage]);

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${import.meta.env.VITE_API_URL}/stats`);
      setStats(res.data);
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  };

  const handleLogout = () => {
    sessionStorage.removeItem('adminSecret');
    setCurrentPage('home');
  };

  const handlePublish = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage('');

    const adminSecret = sessionStorage.getItem('adminSecret');
    if (!adminSecret) {
      setMessage('Session expired. Please login again.');
      setCurrentPage('adminLogin');
      return;
    }

    try {
      const res = await axios.post(
        `${import.meta.env.VITE_API_URL}/publish`,
        new URLSearchParams({ title, content }),
        {
          headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'admin-secret': adminSecret
          }
        }
      );

      setMessage(res.data.message);
      setTitle('');
      setContent('');
      fetchStats(); // Refresh stats
    } catch (error) {
      console.error('Publishing error:', error);
      if (error.response?.status === 401) {
        setMessage('Unauthorized. Please login again.');
        sessionStorage.removeItem('adminSecret');
        setCurrentPage('adminLogin');
      } else {
        setMessage(error.response?.data?.detail || 'Publishing failed. Try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#1e1e1e] text-white p-6">
      <div className="max-w-4xl mx-auto">
        <div className="flex justify-between items-center mb-8">
          <h1 className="text-4xl font-bold text-[#5afad6]">Admin Dashboard</h1>
          <button
            onClick={handleLogout}
            className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition-colors"
          >
            Logout
          </button>
        </div>
        
        {/* Stats */}
        <div className="grid grid-cols-2 gap-4 mb-8">
          <div className="bg-gray-800 p-6 rounded-lg">
            <h3 className="text-lg font-semibold text-[#5afad6]">Subscribers</h3>
            <p className="text-3xl font-bold">{stats.subscribers}</p>
          </div>
          <div className="bg-gray-800 p-6 rounded-lg">
            <h3 className="text-lg font-semibold text-[#5afad6]">Articles</h3>
            <p className="text-3xl font-bold">{stats.articles}</p>
          </div>
        </div>

        {/* Publish Form */}
        <div className="bg-gray-800 p-6 rounded-lg">
          <h2 className="text-2xl font-bold mb-6">Publish New Article</h2>
          
          <form onSubmit={handlePublish} className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-2">Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full p-3 bg-gray-700 text-white rounded-lg outline-none focus:ring-2 focus:ring-[#5afad6]"
                placeholder="Enter article title"
              />
            </div>
            
            <div>
              <label className="block text-sm font-medium mb-2">Content</label>
              <textarea
                required
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={10}
                className="w-full p-3 bg-gray-700 text-white rounded-lg outline-none focus:ring-2 focus:ring-[#5afad6]"
                placeholder="Write your article content (HTML supported)"
              />
            </div>
            
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#5afad6] text-black font-semibold py-3 rounded-lg hover:bg-[#4be8c0] transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? 'Publishing...' : 'Publish & Send to Subscribers'}
            </button>
          </form>

          {message && (
            <p className={`mt-4 text-sm font-medium ${
              message.includes('published') ? 'text-green-400' : 'text-red-400'
            }`}>
              {message}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}