-- ============================================================================
-- Script: 01_create_database.sql
-- Purpose: Create the EnterpriseSalesDW database if it does not already exist.
-- Target: Microsoft SQL Server
-- ============================================================================

USE master;
GO

IF DB_ID(N'EnterpriseSalesDW') IS NULL
BEGIN
    CREATE DATABASE EnterpriseSalesDW;
    PRINT 'Database EnterpriseSalesDW created successfully.';
END
ELSE
BEGIN
    PRINT 'Database EnterpriseSalesDW already exists.';
END
GO
