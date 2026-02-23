# Performance Optimization Tips

## Problem: Slow Feature Extraction

If extraction is taking too long (e.g., only 26 records/minute), here are optimizations:

## Solution: Parallel Processing

The updated code now uses **parallel processing** by default, which can speed up extraction by **5-10x**.

### Key Improvements

1. **Parallel API Calls**: Uses `ThreadPoolExecutor` to make multiple API calls simultaneously
2. **Default Workers**: 10 parallel workers (configurable)
3. **Checkpoint/Resume**: Saves progress periodically so you can resume if interrupted
4. **Better Progress Tracking**: Shows records/second and ETA
5. **Retry Logic**: Automatic retries with exponential backoff

### Usage

**Default (parallel, 10 workers):**
```bash
python main.py --data ../data/reports.jsonl
```

**Increase parallelism (20 workers):**
```bash
python main.py --data ../data/reports.jsonl --max-workers 20
```

**Disable parallel (if hitting rate limits):**
```bash
python main.py --data ../data/reports.jsonl --no-parallel
```

### Expected Performance

- **Sequential**: ~26 records/minute (2.3 sec/record)
- **Parallel (10 workers)**: ~130-260 records/minute (0.2-0.5 sec/record)
- **Parallel (20 workers)**: ~260-520 records/minute (0.1-0.2 sec/record)

*Note: Actual speed depends on API response times and rate limits*

### Checkpoint/Resume

If extraction is interrupted, you can resume:
```bash
# The checkpoint file is automatically used on next run
python main.py --data ../data/reports.jsonl --checkpoint features/extraction_checkpoint.json
```

### Rate Limiting

If you hit OpenAI rate limits:
1. Reduce `--max-workers` (try 5 instead of 10)
2. Use `--no-parallel` for sequential processing
3. Check your OpenAI account limits

### Cost Considerations

- Parallel processing doesn't increase cost (same number of API calls)
- Faster extraction = less time waiting
- Checkpoint saves progress = no wasted API calls on restart

### Monitoring Progress

The output now shows:
```
[786/48531] (15.2 rec/sec, ETA: 52.3 min) - 99c61ddad...
```

- Current progress: `[completed/total]`
- Processing rate: `rec/sec`
- Estimated time remaining: `ETA in minutes`
