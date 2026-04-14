package com.example.demo_test.mapper;

import com.example.demo_test.entity.AuditTerm;
import org.apache.ibatis.annotations.Mapper;
import java.util.List;

@Mapper
public interface AuditTermMapper {
    List<AuditTerm> findAll();
    AuditTerm findById(Long id);
    void insert(AuditTerm auditTerm);
    void update(AuditTerm auditTerm);
    void deleteById(Long id);
}
