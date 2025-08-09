import { NextRequest, NextResponse } from 'next/server';

export async function GET(request: NextRequest) {
  try {
    // Mock approval request statistics
    // In a real implementation, this would aggregate data from the database
    const stats = {
      total_requests: 25,
      pending: 5,
      approved: 15,
      rejected: 3,
      expired: 2,
      by_validation_type: {
        data_quality: 10,
        schema_validation: 8,
        performance_check: 4,
        security_scan: 3
      },
      recent_activity: [
        {
          date: '2024-01-16',
          approved: 3,
          rejected: 1,
          submitted: 2
        },
        {
          date: '2024-01-15',
          approved: 2,
          rejected: 0,
          submitted: 4
        },
        {
          date: '2024-01-14',
          approved: 1,
          rejected: 1,
          submitted: 1
        }
      ],
      average_approval_time_hours: 18.5,
      approval_rate: 0.75
    };

    return NextResponse.json({
      success: true,
      stats
    });

  } catch (error) {
    console.error('Error fetching approval request stats:', error);
    return NextResponse.json(
      { error: 'Failed to fetch approval request statistics' },
      { status: 500 }
    );
  }
}