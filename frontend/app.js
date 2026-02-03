const express = require('express');
const axios = require('axios');
const app = express();

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:5000';

// Middleware
app.use(express.urlencoded({ extended: true }));
app.use(express.json());
app.set('view engine', 'ejs');
app.use(express.static('public'));

// Routes
app.get('/', async (req, res) => {
    try {
        const [pollsResponse, statsResponse] = await Promise.all([
            axios.get(`${BACKEND_URL}/polls`),
            axios.get(`${BACKEND_URL}/stats`)
        ]);
        
        res.render('index', { 
            polls: pollsResponse.data,
            stats: statsResponse.data,
            success: req.query.success || null,
            error: req.query.error || null
        });
    } catch (error) {
        console.error('Error loading polls:', error.message);
        res.render('index', { 
            polls: [],
            stats: {},
            error: 'Gagal memuat data dari backend'
        });
    }
});

app.get('/poll/:id', async (req, res) => {
    try {
        const pollResponse = await axios.get(`${BACKEND_URL}/polls/${req.params.id}`);
        res.render('poll', { 
            poll: pollResponse.data,
            error: req.query.error || null
        });
    } catch (error) {
        console.error('Error loading poll:', error.message);
        res.redirect('/?error=' + encodeURIComponent('Polling tidak ditemukan'));
    }
});

app.post('/poll/:id/vote', async (req, res) => {
    try {
        if (!req.body.option_id) {
            return res.redirect(`/poll/${req.params.id}?error=${encodeURIComponent('Silakan pilih opsi terlebih dahulu')}`);
        }
        
        await axios.post(`${BACKEND_URL}/polls/${req.params.id}/vote`, {
            option_id: parseInt(req.body.option_id)
        });
        res.redirect(`/poll/${req.params.id}/results`);
    } catch (error) {
        console.error('Error voting:', error.message);
        const errorMessage = error.response?.data?.error || 'Gagal memberikan suara';
        res.redirect(`/poll/${req.params.id}?error=${encodeURIComponent(errorMessage)}`);
    }
});

app.get('/poll/:id/results', async (req, res) => {
    try {
        const resultsResponse = await axios.get(`${BACKEND_URL}/polls/${req.params.id}/results`);
        res.render('results', { 
            results: resultsResponse.data,
            error: req.query.error || null
        });
    } catch (error) {
        console.error('Error loading results:', error.message);
        res.redirect(`/poll/${req.params.id}?error=${encodeURIComponent('Gagal memuat hasil')}`);
    }
});

app.get('/create', (req, res) => {
    res.render('create', { 
        error: req.query.error || null,
        formData: req.query.formData ? JSON.parse(req.query.formData) : {}
    });
});

app.post('/create', async (req, res) => {
    try {
        const options = Array.isArray(req.body.options) 
            ? req.body.options.filter(opt => opt && opt.trim() !== '')
            : [req.body.options].filter(opt => opt && opt.trim() !== '');
        
        if (options.length < 2) {
            return res.redirect('/create?error=' + encodeURIComponent('Minimal 2 opsi diperlukan') + 
                              '&formData=' + encodeURIComponent(JSON.stringify(req.body)));
        }
        
        const pollData = {
            id: req.body.poll_id || `poll_${Date.now()}`,
            title: req.body.title,
            description: req.body.description,
            options: options
        };
        
        await axios.post(`${BACKEND_URL}/polls`, pollData);
        res.redirect('/?success=' + encodeURIComponent('Polling berhasil dibuat!'));
    } catch (error) {
        console.error('Error creating poll:', error.message);
        const errorMessage = error.response?.data?.error || 'Gagal membuat polling';
        res.redirect('/create?error=' + encodeURIComponent(errorMessage) + 
                    '&formData=' + encodeURIComponent(JSON.stringify(req.body)));
    }
});

// Fitur Hapus Polling
app.post('/poll/:id/delete', async (req, res) => {
    try {
        await axios.delete(`${BACKEND_URL}/polls/${req.params.id}`);
        res.redirect('/?success=' + encodeURIComponent('Polling berhasil dihapus!'));
    } catch (error) {
        console.error('Error deleting poll:', error.message);
        const errorMessage = error.response?.data?.error || 'Gagal menghapus polling';
        res.redirect('/?error=' + encodeURIComponent(errorMessage));
    }
});

app.get('/health', async (req, res) => {
    try {
        const healthResponse = await axios.get(`${BACKEND_URL}/health`);
        res.json({
            frontend: 'sehat',
            backend: healthResponse.data
        });
    } catch (error) {
        res.status(500).json({
            frontend: 'sehat',
            backend: 'tidak terjangkau',
            error: error.message
        });
    }
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
    console.log(`🚀 Frontend server berjalan di port ${PORT}`);
    console.log(`🔗 Backend URL: ${BACKEND_URL}`);
});