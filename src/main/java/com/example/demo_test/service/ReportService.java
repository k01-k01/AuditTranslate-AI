package com.example.demo_test.service;

import com.example.demo_test.entity.ReportHistory;
import com.example.demo_test.mapper.ReportHistoryMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
@RequiredArgsConstructor
@Slf4j
public class ReportService {
    
    private final ReportHistoryMapper reportHistoryMapper;
    
    public ReportHistory save(ReportHistory history) {
        reportHistoryMapper.insert(history);
        return history;
    }
    
    public List<ReportHistory> getHistory(int limit) {
        return reportHistoryMapper.findRecent(limit);
    }
    
    public ReportHistory getById(Long id) {
        return reportHistoryMapper.findById(id);
    }
    
    public void deleteHistory(Long id) {
        reportHistoryMapper.deleteById(id);
    }
    
    public void clearHistory() {
        List<ReportHistory> all = reportHistoryMapper.findAll();
        for (ReportHistory history : all) {
            reportHistoryMapper.deleteById(history.getId());
        }
    }
}
