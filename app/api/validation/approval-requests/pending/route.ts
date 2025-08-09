import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  try {
    // Mock pending approval requests
    // In a real implementation, this would fetch from the database
    const pendingRequests = [
      {
        id: 1,
        job_id: 1,
        validation_rules: ['data_quality', 'schema_validation'],
        status: 'pending',
        requested_by: 'user1@company.com',
        requested_at: '2024-01-15T10:30:00Z',
        job_name: 'spark-etl-job',
        description: 'Request approval for data quality validation'
      },
      {
        id: 2,
        job_id: 2,
        validation_rules: ['performance_check'],
        status: 'pending',
        requested_by: 'user2@company.com',
        requested_at: '2024-01-16T14:20:00Z',
        job_name: 'data-validation',
        description: 'Request approval for performance validation'
      }
    ];

    return NextResponse.json({
      success: true,
      count: pendingRequests.length,
      pending_requests: pendingRequests
    });

  } catch (error) {
    console.error('Error fetching pending approval requests:', error);
    return NextResponse.json(
      { error: 'Failed to fetch pending approval requests' },
      { status: 500 }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { job_id, validation_rules, description } = body;

    if (!job_id || !validation_rules || !Array.isArray(validation_rules)) {
      return NextResponse.json(
        { error: 'job_id and validation_rules (array) are required' },
        { status: 400 }
      );
    }

    // Mock creating a new approval request
    const newRequest = {
      id: Date.now(), // Mock ID
      job_id,
      validation_rules,
      status: 'pending',
      requested_by: 'current-user@company.com', // In real app, get from session
      requested_at: new Date().toISOString(),
      description: description || 'Validation approval request'
    };

    return NextResponse.json({
      success: true,
      message: 'Approval request created successfully',
      request: newRequest
    }, { status: 201 });

  } catch (error) {
    console.error('Error creating approval request:', error);
    return NextResponse.json(
      { error: 'Failed to create approval request' },
      { status: 500 }
    );
  }
}