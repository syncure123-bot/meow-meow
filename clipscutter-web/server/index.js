import express from 'express';
import cors from 'cors';
import { exec } from 'child_process';
import path from 'path';
import fs from 'fs';
import { promisify } from 'util';
import morgan from 'morgan';
import helmet from 'helmet';

const execPromise = promisify(exec);
const app = express();
const PORT = process.env.PORT || 5001;
const DOWNLOADS_DIR = path.join(process.cwd(), 'downloads');

// Ensure downloads directory exists
if (!fs.existsSync(DOWNLOADS_DIR)) fs.mkdirSync(DOWNLOADS_DIR);

app.use(cors());
app.use(express.json());
app.use(helmet({ crossOriginResourcePolicy: false })); // Allow serving downloads
app.use(morgan('dev'));
app.use('/downloads', express.static(DOWNLOADS_DIR));

// Endpoint to fetch video metadata
app.get('/api/info', async (req, res) => {
    const { url } = req.query;
    if (!url) return res.status(400).json({ error: 'URL is required' });

    try {
        const { stdout } = await execPromise(`yt-dlp -j "${url}"`);
        const info = JSON.parse(stdout);
        res.json({
            id: info.id,
            title: info.title,
            thumbnail: info.thumbnail,
            duration: info.duration,
            formats: info.formats.map(f => ({
                format_id: f.format_id,
                ext: f.ext,
                resolution: f.resolution,
                filesize: f.filesize,
                height: f.height
            }))
        });
    } catch (error) {
        console.error('Metadata Error:', error);
        res.status(500).json({ error: 'Failed to fetch video metadata', details: error.message });
    }
});

// Endpoint to process clip
app.post('/api/process', async (req, res) => {
    const { url, start, end, quality, format } = req.body;
    
    if (!url || start === undefined || end === undefined) {
        return res.status(400).json({ error: 'Missing required parameters' });
    }

    const timestamp = Date.now();
    const outputFilename = `clip_${timestamp}.${format === 'mp3' ? 'mp3' : 'mp4'}`;
    const outputPath = path.join(DOWNLOADS_DIR, outputFilename);

    // Build quality filter
    let formatFilter = 'bestvideo[height<=1080]+bestaudio/best';
    if (quality === '2160') formatFilter = 'bestvideo[height<=2160]+bestaudio/best';
    if (quality === '1440') formatFilter = 'bestvideo[height<=1440]+bestaudio/best';
    if (quality === '720') formatFilter = 'bestvideo[height<=720]+bestaudio/best';
    if (quality === '480') formatFilter = 'bestvideo[height<=480]+bestaudio/best';
    
    if (format === 'mp3') formatFilter = 'bestaudio/best';

    // Build yt-dlp command
    // Using --download-sections with precise timestamps
    const startStr = new Date(start * 1000).toISOString().substr(11, 12);
    const endStr = new Date(end * 1000).toISOString().substr(11, 12);
    const section = `*${startStr}-${endStr}`;

    const command = `yt-dlp --download-sections "${section}" -f "${formatFilter}" --merge-output-format mp4 -o "${outputPath}" "${url}"`;
    const audioCommand = `yt-dlp --download-sections "${section}" -x --audio-format mp3 -o "${outputPath}" "${url}"`;

    const finalCommand = format === 'mp3' ? audioCommand : command;

    try {
        console.log(`Executing: ${finalCommand}`);
        await execPromise(finalCommand);
        
        res.json({
            success: true,
            downloadUrl: `http://localhost:${PORT}/downloads/${outputFilename}`,
            filename: outputFilename
        });
    } catch (error) {
        console.error('Process Error:', error);
        res.status(500).json({ error: 'Failed to process clip', details: error.message });
    }
});

app.listen(PORT, () => console.log(`Backend server running on http://localhost:${PORT}`));
