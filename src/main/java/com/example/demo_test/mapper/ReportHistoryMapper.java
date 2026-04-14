package com.example.demo_test.mapper;

import com.example.demo_test.entity.ReportHistory;
import org.apache.ibatis.annotations.Mapper;
import java.util.List;

@Mapper
public interface ReportHistoryMapper {
    List<ReportHistory> findAll();
    ReportHistory findById(Long id);
    void insert(ReportHistory reportHistory);
    void deleteById(Long id);
    List<ReportHistory> findRecent(int limit);
}
